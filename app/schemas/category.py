from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator


class CategoryCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    name: str = Field(
        max_length=150, min_length=1, description="Nome da categoria", examples=["Saúde"]
    )
    color: str = Field(
        pattern=r"^#[0-9a-fA-F]{6}$", description="Cor da categoria", examples=["#FF0000"]
    )

    @field_validator("name")
    @classmethod
    def normalize_name(cls, value: str) -> str:
        return " ".join(value.split()).capitalize()

    @field_validator("color")
    @classmethod
    def normalize_color(cls, value: str) -> str:
        return value.upper()


class CategoryRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str = Field(description="ID da categoria")
    name: str = Field(description="Nome da categoria")
    color: str = Field(description="Cor da categoria")
    created_at: datetime = Field(description="Data de criação da categoria")
