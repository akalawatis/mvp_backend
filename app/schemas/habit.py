from datetime import datetime
from typing import Self

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.models.enum import DifficultyEnum, FrequencyEnum
from app.schemas.category import CategoryRead


class HabitCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    name: str = Field(
        max_length=150, min_length=1, description="Nome do hábito", examples=["Beber água"]
    )
    description: str | None = Field(
        default=None,
        max_length=500,
        description="Descrição do hábito",
        examples=["Beber 2 litros de água por dia"],
    )
    category_id: str = Field(description="ID da categoria do hábito", examples=["uuid"])
    difficulty: DifficultyEnum = Field(
        description="Dificuldade do hábito",
        examples=[DifficultyEnum.easy, DifficultyEnum.medium, DifficultyEnum.hard],
    )
    frequency: FrequencyEnum = Field(
        description="Frequência do hábito", examples=[FrequencyEnum.weekly, FrequencyEnum.daily]
    )
    weekly_goal: int | None = Field(
        default=None, ge=1, le=7, description="Meta semanal do hábito", examples=[3]
    )

    @model_validator(mode="after")
    def check_weekly_goal(self) -> Self:
        if self.frequency == FrequencyEnum.weekly and self.weekly_goal is None:
            raise ValueError("Hábitos semanais exigem a meta semanal (weekly_goal)")
        if self.frequency == FrequencyEnum.daily and self.weekly_goal is not None:
            raise ValueError("Hábitos diários não têm meta semanal (weekly_goal)")
        return self

    @field_validator("name")
    @classmethod
    def normalize_name(cls, value: str) -> str:
        return " ".join(value.split()).capitalize()


class HabitRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str = Field(description="ID do hábito")
    name: str = Field(description="Nome do hábito")
    description: str | None = Field(description="Descrição do hábito")
    category_id: str = Field(description="ID da categoria do hábito")
    difficulty: DifficultyEnum = Field(description="Dificuldade do hábito")
    frequency: FrequencyEnum = Field(description="Frequência do hábito")
    weekly_goal: int | None = Field(description="Meta semanal do hábito")
    active: bool = Field(description="Indica se o hábito está ativo ou não")
    created_at: datetime = Field(description="Data de criação do hábito")
    category: CategoryRead = Field(description="Categoria do hábito")


class HabitUpdate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    name: str | None = Field(
        default=None,
        max_length=150,
        min_length=1,
        description="Nome do hábito",
        examples=["Beber água"],
    )
    description: str | None = Field(
        default=None,
        max_length=500,
        description="Descrição do hábito",
        examples=["Beber 2 litros de água por dia"],
    )
    category_id: str | None = Field(
        default=None, description="ID da categoria do hábito", examples=["uuid"]
    )
    difficulty: DifficultyEnum | None = Field(
        default=None,
        description="Dificuldade do hábito",
        examples=[DifficultyEnum.easy, DifficultyEnum.medium, DifficultyEnum.hard],
    )
    frequency: FrequencyEnum | None = Field(
        default=None,
        description="Frequência do hábito",
        examples=[FrequencyEnum.weekly, FrequencyEnum.daily],
    )
    weekly_goal: int | None = Field(
        default=None, ge=1, le=7, description="Meta semanal do hábito", examples=[3]
    )
    active: bool | None = Field(default=None, description="Indica se o hábito está ativo ou não")

    @field_validator("difficulty", "frequency", "active", "category_id", "name")
    @classmethod
    def validate_not_null(cls, value):
        if value is None:
            raise ValueError("Este campo não pode ser nulo")
        return value

    @field_validator("name")
    @classmethod
    def normalize_name(cls, value: str) -> str:
        return " ".join(value.split()).capitalize()


class HabitStats(BaseModel):
    habit_id: str = Field(description="ID do hábito")
    frequency: FrequencyEnum = Field(
        description="Frequência do hábito",
        examples=[FrequencyEnum.weekly, FrequencyEnum.daily],
    )
    current_streak: int = Field(
        ge=0,
        description="Sequência atual do hábito. A unidade é dias no diário e semanas no semanal",
    )
    best_streak: int = Field(
        ge=0,
        description="Melhor sequência executada do hábito. A unidade é dias no diário e semanas no semanal",
    )
    done_today: bool = Field(description="Verifica se foi feito check-in do hábito hoje")
    completion_rate_30d: int = Field(
        ge=0,
        le=100,
        description="Porcentagem de cumprimento nos últimos 30 dias (ou desde a criação, se o hábito for mais novo)",
    )
    checkins_this_week: int = Field(
        ge=0, le=7, description="Total de check-ins feito na semana, de segunda a domingo"
    )
