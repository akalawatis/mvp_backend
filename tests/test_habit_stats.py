"""Testes da rota GET /habits/{habit_id}/stats.

Usam um SQLite em memória no lugar do database/db.sqlite3 e fixam o "hoje" da rota, para o
resultado não depender do dia em que os testes rodam.
"""

import datetime as dt

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import app
from app.models.category import Category
from app.models.checkin import Checkin
from app.models.enum import DifficultyEnum, FrequencyEnum
from app.models.habit import Habit

# "Hoje" fixo dos testes: quarta-feira, semana de segunda 16/11 a domingo 22/11.
REF = dt.date(2026, 11, 18)


@pytest.fixture
def db():
    # StaticPool + "sqlite://": todas as conexões usam o mesmo banco em memória.
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    Base.metadata.create_all(engine)
    testing_session = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    with testing_session() as session:
        yield session
    engine.dispose()


@pytest.fixture
def client(db, monkeypatch):
    # A rota importou o today() para dentro de app.routers.habit, então é lá que se substitui.
    monkeypatch.setattr("app.routers.habit.today", lambda: REF)
    app.dependency_overrides[get_db] = lambda: db
    # Sem "with": o lifespan não roda, então o banco real não é criado nem populado.
    yield TestClient(app)
    app.dependency_overrides.clear()


def create_habit(
    db: Session,
    *,
    checkin_days_ago: tuple[int, ...] = (),
    frequency: FrequencyEnum = FrequencyEnum.daily,
    weekly_goal: int | None = None,
    active: bool = True,
    created_days_ago: int = 60,
) -> Habit:
    """Grava direto no banco um hábito com check-ins N dias antes do REF (0 = hoje).

    Gravar direto, sem passar pelo POST de check-in, permite montar históricos antigos,
    que a regra dos 3 dias bloquearia.
    """
    category = Category(name="Saúde", color="#00FF00")
    # 12h UTC = 9h em Brasília: a data local continua sendo a do dia.
    created_at = dt.datetime.combine(REF - dt.timedelta(days=created_days_ago), dt.time(12))
    habit = Habit(
        name="Hábito de teste",
        category=category,
        difficulty=DifficultyEnum.easy,
        frequency=frequency,
        weekly_goal=weekly_goal,
        active=active,
        created_at=created_at,
        checkins=[Checkin(checkin_date=REF - dt.timedelta(days=n)) for n in checkin_days_ago],
    )
    db.add(habit)
    db.commit()
    return habit


def get_stats(client: TestClient, habit_id: str) -> dict:
    response = client.get(f"/habits/{habit_id}/stats")
    assert response.status_code == 200
    return response.json()


def test_stats_habit_not_found(client):
    response = client.get("/habits/nao-existe/stats")
    assert response.status_code == 404
    assert response.json() == {"detail": "Hábito não encontrado"}


def test_stats_daily_without_checkins(client, db):
    habit = create_habit(db)
    assert get_stats(client, habit.id) == {
        "habit_id": habit.id,
        "frequency": "daily",
        "current_streak": 0,
        "best_streak": 0,
        "done_today": False,
        "completion_rate_30d": 0,
        "checkins_this_week": 0,
    }


def test_stats_daily_with_current_streak(client, db):
    # hoje, ontem e anteontem = segunda, terça e quarta desta semana
    habit = create_habit(db, checkin_days_ago=(0, 1, 2))
    stats = get_stats(client, habit.id)
    assert stats["current_streak"] == 3
    assert stats["best_streak"] == 3
    assert stats["done_today"] is True
    assert stats["completion_rate_30d"] == 10  # 3 de 30 dias
    assert stats["checkins_this_week"] == 3


def test_stats_daily_best_streak_in_the_past(client, db):
    # sequência antiga de 5 dias (10 a 14 dias atrás) e a atual de 2 (ontem e anteontem)
    habit = create_habit(db, checkin_days_ago=(1, 2, 10, 11, 12, 13, 14))
    stats = get_stats(client, habit.id)
    assert stats["current_streak"] == 2  # ainda não fez hoje, mas não quebrou
    assert stats["best_streak"] == 5
    assert stats["done_today"] is False


def test_stats_weekly(client, db):
    # Meta 3 por semana. Semanas (pela segunda-feira):
    # 12/10, 19/10, 26/10 batidas → recorde de 3 | 02/11 vazia → quebra |
    # 09/11 batida → sequência atual de 1 | 16/11 (atual) com 1 check-in, ainda incompleta
    habit = create_habit(
        db,
        frequency=FrequencyEnum.weekly,
        weekly_goal=3,
        checkin_days_ago=(37, 36, 35, 30, 29, 28, 23, 22, 21, 9, 8, 7, 0),
    )
    stats = get_stats(client, habit.id)
    assert stats["frequency"] == "weekly"
    # a semana atual incompleta não quebra a sequência
    assert stats["current_streak"] == 1
    # garante que a rota chama weekly_best_streak, e não weekly_current_streak de novo
    assert stats["best_streak"] == 3
    assert stats["done_today"] is True
    # 9 check-ins na janela de 30 dias / (3 * 30 / 7 = 12,86 possíveis) = 70%
    assert stats["completion_rate_30d"] == 70
    assert stats["checkins_this_week"] == 1


def test_stats_new_habit_uses_short_window(client, db):
    # criado há 4 dias (janela de 5) e feito em todos eles → 100%, não 5 de 30
    habit = create_habit(db, created_days_ago=4, checkin_days_ago=(0, 1, 2, 3, 4))
    assert get_stats(client, habit.id)["completion_rate_30d"] == 100


def test_stats_archived_habit(client, db):
    # hábito arquivado não aceita check-in novo, mas continua com estatísticas
    habit = create_habit(db, active=False, checkin_days_ago=(1,))
    stats = get_stats(client, habit.id)
    assert stats["current_streak"] == 1
    assert stats["done_today"] is False
