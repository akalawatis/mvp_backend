from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.category import Category
from app.models.enum import FrequencyEnum
from app.models.habit import Habit
from app.schemas.error import ErrorResponse
from app.schemas.habit import HabitCreate, HabitRead, HabitStats, HabitUpdate
from app.services.streak import (
    checkins_this_week,
    completion_rate,
    daily_best_streak,
    daily_current_streak,
    weekly_best_streak,
    weekly_current_streak,
)
from app.utils.dates import to_local_date, today


def get_habit_or_404(db: Session, habit_id: str) -> Habit:
    habit = db.query(Habit).filter(Habit.id == habit_id).first()
    if habit is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Hábito não encontrado")
    return habit


router = APIRouter(prefix="/habits", tags=["habits"])


@router.post(
    "",
    response_model=HabitRead,
    status_code=status.HTTP_201_CREATED,
    responses={
        status.HTTP_404_NOT_FOUND: {
            "model": ErrorResponse,
            "description": "Categoria não encontrada",
        }
    },
    summary="Criar hábito",
)
def create_habit(habit: HabitCreate, db: Annotated[Session, Depends(get_db)]):
    """
    Cria um novo hábito.
    """
    new_habit = Habit(**habit.model_dump())
    if db.query(Category).filter(Category.id == new_habit.category_id).first() is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Categoria não encontrada"
        )
    db.add(new_habit)
    db.commit()
    db.refresh(new_habit)
    return new_habit


@router.get(
    "",
    response_model=list[HabitRead],
    summary="Listar hábitos",
)
def list_habits(
    db: Annotated[Session, Depends(get_db)],
    active: Annotated[bool | None, Query(description="Filtrar por status ativo")] = None,
    category_id: Annotated[str | None, Query(description="Filtrar por ID da categoria")] = None,
):
    """
    Retorna uma lista de hábitos.
    """
    query = db.query(Habit)
    if active is not None:
        query = query.filter(Habit.active == active)
    if category_id is not None:
        query = query.filter(Habit.category_id == category_id)
    habits = query.order_by(Habit.name).all()
    return habits


@router.get(
    "/{habit_id}",
    response_model=HabitRead,
    responses={
        status.HTTP_404_NOT_FOUND: {
            "model": ErrorResponse,
            "description": "Hábito não encontrado",
        }
    },
    summary="Obter hábito por ID",
)
def get_habit(habit_id: str, db: Annotated[Session, Depends(get_db)]):
    """
    Retorna um hábito pelo ID.
    """
    habit = get_habit_or_404(db, habit_id)
    return habit


@router.get(
    "/{habit_id}/stats",
    response_model=HabitStats,
    summary="Listar estatisticas de um habito",
    responses={
        status.HTTP_404_NOT_FOUND: {"model": ErrorResponse, "description": "Habito não encontrado"}
    },
)
def get_habit_stats(habit_id: str, db: Annotated[Session, Depends(get_db)]):
    """Retorna as estatisticas de um habito"""
    habit = get_habit_or_404(db, habit_id)
    dates = {c.checkin_date for c in habit.checkins}
    current_day = today()
    created_on = to_local_date(habit.created_at)
    done_today = current_day in dates
    rate = completion_rate(dates, habit.frequency, habit.weekly_goal, created_on, current_day)
    total_checkins_this_week = checkins_this_week(dates, current_day)
    if habit.frequency == FrequencyEnum.weekly and habit.weekly_goal is not None:
        current_streak = weekly_current_streak(dates, habit.weekly_goal, current_day)
        best_streak = weekly_best_streak(dates, habit.weekly_goal)
    else:
        current_streak = daily_current_streak(dates, current_day)
        best_streak = daily_best_streak(dates)
    return HabitStats(
        habit_id=habit.id,
        frequency=habit.frequency,
        current_streak=current_streak,
        best_streak=best_streak,
        completion_rate_30d=rate,
        done_today=done_today,
        checkins_this_week=total_checkins_this_week,
    )


@router.patch(
    "/{habit_id}",
    response_model=HabitRead,
    responses={
        status.HTTP_404_NOT_FOUND: {
            "model": ErrorResponse,
            "description": "Hábito ou categoria não encontrados",
        },
        status.HTTP_422_UNPROCESSABLE_CONTENT: {
            "model": ErrorResponse,
            "description": (
                "Dados inválidos ou regra da meta semanal violada: hábitos semanais exigem "
                "weekly_goal e hábitos diários não podem ter weekly_goal"
            ),
        },
    },
    summary="Atualizar hábito",
)
def update_habit(
    habit_id: str,
    habit_update: HabitUpdate,
    db: Annotated[Session, Depends(get_db)],
):
    """
    Atualiza um hábito existente.
    """
    habit = get_habit_or_404(db, habit_id)
    data = habit_update.model_dump(exclude_unset=True)
    if (
        data.get("category_id")
        and db.query(Category).filter(Category.id == data["category_id"]).first() is None
    ):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Categoria não encontrada"
        )

    final_frequency = data.get("frequency", habit.frequency)
    final_weekly_goal = data.get("weekly_goal", habit.weekly_goal)
    if final_frequency == "weekly" and final_weekly_goal is None:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Hábitos semanais exigem a meta semanal (weekly_goal)",
        )
    if final_frequency == "daily" and final_weekly_goal is not None:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Hábitos diários não têm meta semanal (weekly_goal)",
        )
    for key, value in data.items():
        setattr(habit, key, value)

    db.commit()
    db.refresh(habit)
    return habit


@router.delete(
    "/{habit_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    responses={
        status.HTTP_404_NOT_FOUND: {
            "model": ErrorResponse,
            "description": "Hábito não encontrado",
        }
    },
    summary="Deletar hábito",
)
def delete_habit(habit_id: str, db: Annotated[Session, Depends(get_db)]):
    """
    Deleta um hábito existente.
    """
    habit = get_habit_or_404(db, habit_id)
    db.delete(habit)
    db.commit()
