from pydantic import BaseModel, Field


class ErrorResponse(BaseModel):
    """Formato padrão de erro da API."""

    detail: str = Field(examples=["Categoria já existe", "Categoria não encontrada"])
