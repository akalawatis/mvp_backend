from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.profile import Profile
from app.models.xp_event import XpEvent
from app.schemas.error import ErrorResponse
from app.schemas.profile import ProfileRead, ProfileUpdate
from app.services.gamification import level_from_xp, level_progress, title_for_level

router = APIRouter(prefix="/profile", tags=["profile"])


def get_profile_or_404(db: Session) -> Profile:
    # aqui não temos profile_id pois existirá um único profile no banco quando for inicializado o projeto
    profile = db.query(Profile).first()
    if profile is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Perfil não encontrado")
    return profile


def get_total_xp(db: Session) -> int:
    # Se não tiver pontos de xp, retorna 0 ao invés de NULL
    total_xp = db.query(func.sum(XpEvent.points)).scalar() or 0
    return total_xp


def build_profile_read(db: Session, profile: Profile) -> ProfileRead:
    total_xp = get_total_xp(db)
    level = level_from_xp(total_xp)
    title = title_for_level(level)
    xp_level, xp_level_cap = level_progress(total_xp)
    build_profile = ProfileRead(
        id=profile.id,
        name=profile.name,
        created_at=profile.created_at,
        total_xp=total_xp,
        level=level,
        title=title,
        xp_in_level=xp_level,
        xp_to_next_level=xp_level_cap - xp_level,
    )
    return build_profile


@router.get(
    "",
    response_model=ProfileRead,
    summary="Obter perfil do usuário",
    status_code=status.HTTP_200_OK,
    responses={
        status.HTTP_404_NOT_FOUND: {"model": ErrorResponse, "description": "Perfil não encontrado"}
    },
)
def read_profile(db: Annotated[Session, Depends(get_db)]):
    """Retorna o perfil do usuário, incluindo nome, total de XP, nível, título e progresso para o próximo nível"""
    db_profile = get_profile_or_404(db)
    profile = build_profile_read(db, db_profile)
    return profile


@router.put(
    "",
    response_model=ProfileRead,
    summary="Atualizar perfil do usuário",
    status_code=status.HTTP_200_OK,
    responses={
        status.HTTP_404_NOT_FOUND: {
            "model": ErrorResponse,
            "description": "Perfil não encontrado",
        },
        status.HTTP_422_UNPROCESSABLE_CONTENT: {
            "model": ErrorResponse,
            "description": "Nome ausente, vazio ou fora do tamanho (2 a 50 caracteres)",
        },
    },
)
def update_profile(profile_update: ProfileUpdate, db: Annotated[Session, Depends(get_db)]):
    """Atualiza o perfil do usuário"""

    db_profile = get_profile_or_404(db)
    db_profile.name = profile_update.name
    db.commit()
    db.refresh(db_profile)
    profile = build_profile_read(db, db_profile)
    return profile
