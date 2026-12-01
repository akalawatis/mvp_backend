import datetime as dt
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.checkin import Checkin
from app.models.xp_event import XpEvent
from app.routers.habit import get_habit_or_404
from app.routers.profile import get_total_xp
from app.schemas.checkin import CheckinCreate, CheckinRead, CheckinWithXpRead, XpGainRead
from app.schemas.error import ErrorResponse
from app.services.gamification import checkin_xp_gains, level_from_xp
from app.services.streak import current_streak
from app.utils.dates import to_local_date, today, validate_checkin_date

router = APIRouter(prefix="/habits/{habit_id}/checkins", tags=["checkins"])


@router.post(
    "",
    response_model=CheckinWithXpRead,
    status_code=status.HTTP_201_CREATED,
    responses={
        status.HTTP_404_NOT_FOUND: {"model": ErrorResponse, "description": "Hábito não encontrado"},
        status.HTTP_409_CONFLICT: {
            "model": ErrorResponse,
            "description": "Já existe check-in para este hábito nesta data",
        },
        status.HTTP_422_UNPROCESSABLE_CONTENT: {
            "model": ErrorResponse,
            "description": (
                "Dados inválidos ou data fora das regras: não pode ser futura, nem de mais de "
                "3 dias atrás, nem anterior à criação do hábito;"
                " ou hábito arquivado."
            ),
        },
    },
    summary="Registrar check-in",
)
def create_checkin(habit_id: str, body: CheckinCreate, db: Annotated[Session, Depends(get_db)]):
    """
    Registra o check-in de um hábito. Usa o timezone BRT (UTC-3).
    Caso não seja enviado o `checkin_date`, usa a data atual.
    A resposta traz o XP ganho, o nível e se subiu de nível.
    """
    habit = get_habit_or_404(db, habit_id)
    if not habit.active:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Hábito arquivado não aceita check-in",
        )
    current_date = today()
    checkin_date = body.checkin_date or current_date
    try:
        validate_checkin_date(checkin_date, current_date, to_local_date(habit.created_at))
    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(error)
        ) from error
    dates = {checkin.checkin_date for checkin in habit.checkins}
    streak_before = current_streak(dates, habit.frequency, habit.weekly_goal, current_date)
    streak_after = current_streak(
        dates | {checkin_date}, habit.frequency, habit.weekly_goal, current_date
    )
    gains = checkin_xp_gains(habit.difficulty, habit.frequency, streak_before, streak_after)
    xp_before = get_total_xp(db)
    xp_earned = sum(gain.points for gain in gains)
    xp_after = xp_before + xp_earned
    checkin = Checkin(habit_id=habit.id, checkin_date=checkin_date, observation=body.observation)
    level_before = level_from_xp(xp_before)
    level_after = level_from_xp(xp_after)
    for gain in gains:
        checkin.xp_events.append(
            XpEvent(source=gain.source, points=gain.points, description=gain.description)
        )
    db.add(checkin)
    try:
        db.commit()
    except IntegrityError as error:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Já existe check-in para este hábito nesta data",
        ) from error
    db.refresh(checkin)

    return CheckinWithXpRead(
        checkin=CheckinRead.model_validate(checkin),
        xp_gains=[XpGainRead.model_validate(gain) for gain in gains],
        xp_earned=xp_earned,
        level=level_after,
        level_up=level_after > level_before,
    )


@router.get(
    "",
    response_model=list[CheckinRead],
    responses={
        status.HTTP_404_NOT_FOUND: {"model": ErrorResponse, "description": "Hábito não encontrado"},
        status.HTTP_422_UNPROCESSABLE_CONTENT: {
            "model": ErrorResponse,
            "description": "Datas inválidas ou data inicial maior que a data final",
        },
    },
    summary="Listar check-ins do hábito",
)
def list_checkins(
    habit_id: str,
    db: Annotated[Session, Depends(get_db)],
    start_date: Annotated[
        dt.date | None, Query(description="Data inicial do filtro (inclusive)")
    ] = None,
    end_date: Annotated[
        dt.date | None, Query(description="Data final do filtro (inclusive)")
    ] = None,
):
    """
    Lista os check-ins de um hábito, do mais recente para o mais antigo, com filtro opcional
    por período.
    """
    get_habit_or_404(db, habit_id)
    if start_date is not None and end_date is not None and start_date > end_date:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="A data inicial não pode ser maior que a data final",
        )

    query = db.query(Checkin).filter(Checkin.habit_id == habit_id)
    if start_date is not None:
        query = query.filter(Checkin.checkin_date >= start_date)
    if end_date is not None:
        query = query.filter(Checkin.checkin_date <= end_date)
    return query.order_by(Checkin.checkin_date.desc()).all()


@router.delete(
    "/{checkin_date}",
    status_code=status.HTTP_204_NO_CONTENT,
    responses={
        status.HTTP_404_NOT_FOUND: {
            "model": ErrorResponse,
            "description": "Hábito ou check-in não encontrados",
        }
    },
    summary="Desfazer check-in",
)
def delete_checkin(habit_id: str, checkin_date: dt.date, db: Annotated[Session, Depends(get_db)]):
    """
    Remove o check-in de um hábito na data informada (formato AAAA-MM-DD).
    """
    get_habit_or_404(db, habit_id)
    checkin = (
        db.query(Checkin)
        .filter(Checkin.habit_id == habit_id, Checkin.checkin_date == checkin_date)
        .first()
    )

    if checkin is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Check-in não encontrado")
    db.delete(checkin)
    db.commit()
