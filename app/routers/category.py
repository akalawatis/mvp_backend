from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.category import Category
from app.schemas.category import CategoryCreate, CategoryRead
from app.schemas.error import ErrorResponse

router = APIRouter(prefix="/categories", tags=["categories"])


@router.get("", response_model=list[CategoryRead], summary="Listar categorias")
def list_categories(db: Annotated[Session, Depends(get_db)]):
    """
    Retorna uma lista de categorias.
    """
    categories = db.query(Category).order_by(Category.name).all()
    return categories


@router.post(
    "",
    response_model=CategoryRead,
    status_code=status.HTTP_201_CREATED,
    responses={
        status.HTTP_409_CONFLICT: {"model": ErrorResponse, "description": "Categoria já existe"}
    },
    summary="Criar categoria",
)
def create_category(category: CategoryCreate, db: Annotated[Session, Depends(get_db)]):
    """
    Cria uma nova categoria.
    """

    new_category = Category(name=category.name, color=category.color)
    db.add(new_category)
    try:
        db.commit()
    except IntegrityError as error:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail="Categoria já existe"
        ) from error
    db.refresh(new_category)
    return new_category
