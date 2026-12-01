import datetime as dt

import pytest

from app.models.enum import FrequencyEnum
from app.services.streak import (
    checkins_this_week,
    completion_rate,
    current_streak,
    daily_best_streak,
    daily_current_streak,
    week_start,
    weekly_best_streak,
    weekly_current_streak,
)

# "Hoje" fixo dos testes, para o resultado não depender do dia em que rodam.
REF = dt.date(2026, 11, 18)


def days_ago(*ns: int) -> set[dt.date]:
    """Monta o conjunto de datas a partir de "quantos dias antes do REF": 0 = hoje, 1 = ontem."""
    return {REF - dt.timedelta(days=n) for n in ns}


@pytest.mark.parametrize(
    ("dates", "expected"),
    [
        (set(), 0),  # sem check-ins
        (days_ago(0), 1),  # só hoje
        (days_ago(0, 1, 2), 3),  # hoje, ontem e anteontem
        (days_ago(1), 1),  # só ontem: ainda não fez hoje, mas não quebra
        (days_ago(2), 0),  # só anteontem: ontem vazio, quebrou
        (days_ago(0, 1, 3), 2),  # buraco 2 dias atrás: o dia 3 não conta
    ],
)
def test_daily_current_streak(dates, expected):
    assert daily_current_streak(dates, REF) == expected


@pytest.mark.parametrize(
    ("dates", "expected"),
    [
        (set(), 0),  # sem check-ins
        (days_ago(5), 1),  # um dia só
        (days_ago(0, 1, 2), 3),  # uma sequência só
        (days_ago(0, 1, 6, 7, 8, 9), 4),  # recorde no passado (4) maior que o atual (2)
        (days_ago(0, 1, 7, 8), 2),  # empate entre duas sequências de 2
        (days_ago(0, 2, 5), 1),  # nenhum dia seguido
    ],
)
def test_daily_best_streak(dates, expected):
    assert daily_best_streak(dates) == expected


# REF (18/11/2026) é uma quarta-feira. Semanas, pela segunda-feira:
#   atual     = 16/11 a 22/11 → days_ago(0, 1, 2)
#   anterior  = 09/11 a 15/11 → days_ago(3) .. days_ago(9)
#   retrasada = 02/11 a 08/11 → days_ago(10) .. days_ago(16)
WEEKLY_GOAL = 3


@pytest.mark.parametrize(
    ("day", "expected"),
    [
        (dt.date(2026, 11, 18), dt.date(2026, 11, 16)),  # quarta → segunda
        (dt.date(2026, 11, 16), dt.date(2026, 11, 16)),  # segunda → ela mesma
        (dt.date(2026, 11, 22), dt.date(2026, 11, 16)),  # domingo → segunda anterior
        (dt.date(2026, 1, 1), dt.date(2025, 12, 29)),  # virada de ano
    ],
)
def test_week_start(day, expected):
    assert week_start(day) == expected


@pytest.mark.parametrize(
    ("dates", "expected"),
    [
        (set(), 0),  # sem check-ins
        (days_ago(0, 1, 2), 1),  # só a semana atual bateu a meta
        (days_ago(0, 1, 2, 3, 4, 5), 2),  # atual e anterior bateram
        (days_ago(0, 3, 4, 5), 1),  # atual incompleta não quebra; anterior bateu
        (days_ago(3, 4, 5, 10, 11, 12), 2),  # atual vazia; anterior e retrasada bateram
        (days_ago(3, 4), 0),  # anterior abaixo da meta: quebrou
        (days_ago(0, 1, 2, 10, 11, 12), 1),  # buraco na semana anterior
    ],
)
def test_weekly_current_streak(dates, expected):
    assert weekly_current_streak(dates, WEEKLY_GOAL, REF) == expected


@pytest.mark.parametrize(
    ("dates", "expected"),
    [
        (set(), 0),  # sem check-ins
        (days_ago(0, 1, 2), 1),  # uma semana batida
        (days_ago(0, 1, 2, 3, 4, 5, 10, 11, 12), 3),  # três semanas seguidas
        (days_ago(0, 1, 3, 4), 0),  # nenhuma semana bateu a meta
        (days_ago(0, 1, 2, 10, 11, 12), 1),  # duas semanas batidas, mas não seguidas
        (days_ago(0, 1, 2, 3, 4, 5, 17, 18, 19), 2),  # recorde 2, depois buraco, depois 1
    ],
)
def test_weekly_best_streak(dates, expected):
    assert weekly_best_streak(dates, WEEKLY_GOAL) == expected


def test_weekly_streak_year_boundary():
    """Semanas de 29/12/2025 e 05/01/2026 são seguidas, mesmo trocando de ano."""
    dates = {
        dt.date(2025, 12, 29),
        dt.date(2025, 12, 30),
        dt.date(2025, 12, 31),
        dt.date(2026, 1, 5),
        dt.date(2026, 1, 6),
        dt.date(2026, 1, 7),
    }
    reference_date = dt.date(2026, 1, 7)
    assert weekly_current_streak(dates, WEEKLY_GOAL, reference_date) == 2
    assert weekly_best_streak(dates, WEEKLY_GOAL) == 2


# Hábito antigo o bastante para a janela ter os 30 dias inteiros.
OLD_HABIT = REF - dt.timedelta(days=100)


@pytest.mark.parametrize(
    ("dates", "created_on", "expected"),
    [
        (set(), OLD_HABIT, 0),  # sem check-ins
        (days_ago(*range(30)), OLD_HABIT, 100),  # todos os 30 dias
        (days_ago(*range(24)), OLD_HABIT, 80),  # 24 de 30
        (days_ago(*range(18)), OLD_HABIT, 60),  # 18 de 30
        (days_ago(30, 50, 60), OLD_HABIT, 0),  # fora da janela não conta (30 já é o 31º dia)
        (days_ago(*range(10)), REF - dt.timedelta(days=9), 100),  # hábito novo: janela de 10
        (days_ago(*range(5)), REF - dt.timedelta(days=9), 50),  # hábito novo: 5 de 10
        (set(), REF, 0),  # criado hoje, ainda sem check-in (decisão B)
        (days_ago(0), REF, 100),  # criado hoje e feito hoje
    ],
)
def test_completion_rate_daily(dates, created_on, expected):
    assert completion_rate(dates, FrequencyEnum.daily, None, created_on, REF) == expected


# Meta 3 por semana em 30 dias: 3 * 30 / 7 = 12,86 check-ins possíveis.
@pytest.mark.parametrize(
    ("dates", "expected"),
    [
        (set(), 0),  # sem check-ins
        (days_ago(*range(7)), 54),  # 7 / 12,86 = 54,4
        (days_ago(*range(9)), 70),  # 9 / 12,86 = 70
        (days_ago(*range(10)), 78),  # 10 / 12,86 = 77,8, arredonda para cima
        (days_ago(*range(18)), 100),  # 18 / 12,86 = 140, limitado a 100
    ],
)
def test_completion_rate_weekly(dates, expected):
    assert completion_rate(dates, FrequencyEnum.weekly, WEEKLY_GOAL, OLD_HABIT, REF) == expected


# REF (18/11/2026) é uma quarta: a semana dele vai de segunda 16/11 (days_ago(2)) a domingo 22/11.
@pytest.mark.parametrize(
    ("dates", "expected"),
    [
        (set(), 0),  # sem check-ins
        (days_ago(0), 1),  # só hoje
        (days_ago(0, 1, 2), 3),  # segunda, terça e quarta
        (days_ago(2) | {REF + dt.timedelta(days=4)}, 2),  # as duas pontas: segunda e domingo
        (days_ago(3), 0),  # limite: domingo da semana passada não conta
        (days_ago(*range(10)), 3),  # histórico longo: só os 3 dias desta semana contam
    ],
)
def test_checkins_this_week(dates, expected):
    assert checkins_this_week(dates, REF) == expected


@pytest.mark.parametrize(
    ("dates", "frequency", "weekly_goal", "expected"),
    [
        (set(), FrequencyEnum.daily, None, 0),  # sem check-ins
        (days_ago(0, 1, 2), FrequencyEnum.daily, None, 3),  # sequência diária
        (days_ago(0, 1, 2), FrequencyEnum.weekly, 3, 1),  # sequência semanal
        (days_ago(0, 1, 2, 3, 4, 5), FrequencyEnum.weekly, 3, 2),  # duas semanas seg
    ],
)
def test_current_streak(dates, frequency, weekly_goal, expected):
    assert current_streak(dates, frequency, weekly_goal, REF) == expected
