import datetime as dt

from pydantic import BaseModel, ConfigDict, Field, field_validator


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
