import datetime as dt

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models.enum import XpSourceEnum


class CheckinCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    checkin_date: dt.date | None = Field(
        default=None,
        description="Data em que o check-in do hábito foi feito. Se omitida, usa a data de hoje",
        examples=["2026-11-17"],
    )
    observation: str | None = Field(
        default=None,
        max_length=250,
        description="Observação sobre o check-in do hábito",
        examples=["Atividade hoje foi difícil"],
    )

    @field_validator("observation")
    @classmethod
    def empty_observation_to_none(cls, value: str | None) -> str | None:
        return value or None


class CheckinRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str = Field(description="ID do check-in")
    habit_id: str = Field(description="ID do hábito relacionado")
    checkin_date: dt.date = Field(description="Data em que o check-in do hábito foi feito")
    observation: str | None = Field(description="Informação adicional sobre o check-in")
    created_at: dt.datetime = Field(description="Data de criação do check-in")


class XpGainRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    source: XpSourceEnum = Field(description="Fonte do ganho de XP")
    points: int = Field(description="Quantidade de XP ganho")
    description: str = Field(description="Descrição do ganho de XP")


class CheckinWithXpRead(BaseModel):
    checkin: CheckinRead = Field(description="Informações sobre o check-in do hábito")
    xp_gains: list[XpGainRead] = Field(
        description="Informações sobre o ganho de XP associado ao check-in"
    )
    xp_earned: int = Field(
        ge=0, description="Quantidade total de XP ganho com o check-in do hábito"
    )
    level: int = Field(ge=1, description="Nível do usuário após o check-in do hábito")
    level_up: bool = Field(
        description="Indica se o usuário subiu de nível após o check-in do hábito"
    )
