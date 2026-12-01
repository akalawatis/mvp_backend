import datetime as dt

from pydantic import BaseModel, ConfigDict, Field


class ProfileUpdate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    name: str = Field(description="Nome do usuário", min_length=2, max_length=50, examples=["Alex"])


class ProfileRead(BaseModel):
    id: str = Field(description="ID do usuário")
    name: str = Field(description="Nome do usuário")
    created_at: dt.datetime = Field(description="Data de criação do usuário")
    total_xp: int = Field(ge=0, description="Quantidade total de XP do usuário")
    level: int = Field(ge=1, description="Nível do usuário")
    title: str = Field(description="Título do usuário")
    xp_in_level: int = Field(ge=0, description="Quantidade de XP do usuário no nível atual")
    xp_to_next_level: int = Field(
        ge=0, description="XP que ainda falta para alcançar o próximo nível"
    )
