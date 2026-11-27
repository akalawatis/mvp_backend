import pytest

from app.models.enum import DifficultyEnum, FrequencyEnum, XpSourceEnum
from app.services.gamification import (
    XpGain,
    apply_multiplier,
    base_xp,
    checkin_xp_gains,
    crossed_milestones,
    level_from_xp,
    level_progress,
    multiplier_percent,
    title_for_level,
    xp_to_reach_level,
)


@pytest.mark.parametrize(
    ("difficulty", "expected"),
    [(DifficultyEnum.easy, 10), (DifficultyEnum.medium, 20), (DifficultyEnum.hard, 35)],
)
def test_base_xp(difficulty, expected):
    assert base_xp(difficulty) == expected


# Curva de níveis: subir do nível n para o n+1 custa 100 * n, então o acumulado é 50 * n * (n - 1).
@pytest.mark.parametrize(
    ("level", "expected"),
    [
        (1, 0),  # todo mundo começa no nível 1, com 0 de XP
        (2, 100),  # 0 + 100
        (3, 300),  # 100 + 200
        (5, 1000),  # 100 + 200 + 300 + 400
        (10, 4500),
    ],
)
def test_xp_to_reach_level(level, expected):
    assert xp_to_reach_level(level) == expected


@pytest.mark.parametrize(
    ("xp", "expected"),
    [
        (0, 1),  # sem XP: nível mínimo
        (99, 1),  # 1 XP antes de subir
        (100, 2),  # limite: exatamente o necessário para o nível 2
        (299, 2),  # 1 XP antes do nível 3
        (300, 3),  # limite do nível 3
        (4499, 9),  # 1 XP antes do nível 10
        (4500, 10),  # limite do nível 10
    ],
)
def test_level_from_xp(xp, expected):
    assert level_from_xp(xp) == expected


@pytest.mark.parametrize(
    ("level", "expected"),
    [
        (1, "Iniciante"),  # primeiro nível
        (4, "Iniciante"),  # último nível antes de Aprendiz
        (5, "Aprendiz"),  # limite
        (9, "Aprendiz"),  # último antes de Disciplinado
        (10, "Disciplinado"),  # limite
        (19, "Disciplinado"),  # último antes de Mestre
        (20, "Mestre"),  # limite
        (29, "Mestre"),  # último antes de Lenda
        (30, "Lenda"),  # limite
        (50, "Lenda"),  # bem acima da última faixa
    ],
)
def test_title_for_level(level, expected):
    assert title_for_level(level) == expected


def test_title_for_level_invalid():
    # nível < 1 só aconteceria por bug: o level_from_xp sempre devolve no mínimo 1
    with pytest.raises(ValueError, match="no mínimo 1"):
        title_for_level(0)


@pytest.mark.parametrize(
    ("xp", "expected"),
    [
        (0, (0, 100)),  # início do nível 1, que exige 100
        (99, (99, 100)),  # quase subindo
        (100, (0, 200)),  # acabou de chegar ao nível 2, que exige 200
        (350, (50, 300)),  # nível 3 vai de 300 a 600: 50 dentro dele, de 300
        (4499, (899, 900)),  # quase no nível 10
        (4500, (0, 1000)),  # acabou de chegar ao nível 10, que exige 1000
    ],
)
def test_level_progress(xp, expected):
    assert level_progress(xp) == expected


@pytest.mark.parametrize(
    ("streak", "frequency", "expected"),
    [
        (0, FrequencyEnum.daily, 100),
        (6, FrequencyEnum.daily, 100),
        (7, FrequencyEnum.daily, 110),
        (13, FrequencyEnum.daily, 110),
        (14, FrequencyEnum.daily, 120),
        (35, FrequencyEnum.daily, 150),
        (100, FrequencyEnum.daily, 150),
        (0, FrequencyEnum.weekly, 100),
        (1, FrequencyEnum.weekly, 110),
        (5, FrequencyEnum.weekly, 150),
        (10, FrequencyEnum.weekly, 150),
    ],
)
def test_multiplier_percent(streak, frequency, expected):
    assert multiplier_percent(streak, frequency) == expected


@pytest.mark.parametrize(
    ("base", "percent", "expected"),
    [
        (10, 100, 10),
        (35, 110, 39),
        (20, 130, 26),
        (35, 150, 53),
    ],
)
def test_apply_multiplier(base, percent, expected):
    assert apply_multiplier(base, percent) == expected


@pytest.mark.parametrize(
    ("before", "after", "frequency", "expected"),
    [
        (0, 1, FrequencyEnum.daily, []),
        (6, 7, FrequencyEnum.daily, [7]),
        (7, 8, FrequencyEnum.daily, []),
        (3, 31, FrequencyEnum.daily, [7, 30]),
        (3, 100, FrequencyEnum.daily, [7, 30, 100]),
        (99, 100, FrequencyEnum.daily, [100]),
        (0, 1, FrequencyEnum.weekly, []),
        (1, 2, FrequencyEnum.weekly, [2]),
        (2, 3, FrequencyEnum.weekly, []),
        (1, 4, FrequencyEnum.weekly, [2, 4]),
        (4, 4, FrequencyEnum.weekly, []),
        (1, 14, FrequencyEnum.weekly, [2, 4, 14]),
        (13, 14, FrequencyEnum.weekly, [14]),
    ],
)
def test_crossed_milestones(before, after, frequency, expected):
    assert crossed_milestones(before, after, frequency) == expected


@pytest.mark.parametrize(
    ("difficulty", "frequency", "streak_before", "streak_after", "expected"),
    [
        (
            DifficultyEnum.easy,
            FrequencyEnum.daily,
            0,
            1,
            [XpGain(XpSourceEnum.checkin, 10, "Check-in (1,0x)")],
        ),
        (
            DifficultyEnum.easy,
            FrequencyEnum.daily,
            6,
            7,
            [
                XpGain(XpSourceEnum.checkin, 11, "Check-in (1,1x)"),
                XpGain(XpSourceEnum.streak_bonus, 50, "Marco de 7 dias seguidos"),
            ],
        ),
        (
            DifficultyEnum.hard,
            FrequencyEnum.daily,
            6,
            7,
            [
                XpGain(XpSourceEnum.checkin, 39, "Check-in (1,1x)"),
                XpGain(XpSourceEnum.streak_bonus, 50, "Marco de 7 dias seguidos"),
            ],
        ),
        (
            DifficultyEnum.medium,
            FrequencyEnum.weekly,
            3,
            4,
            [
                XpGain(XpSourceEnum.checkin, 28, "Check-in (1,4x)"),
                XpGain(XpSourceEnum.streak_bonus, 200, "Marco de 4 semanas seguidas"),
            ],
        ),
    ],
)
def test_checkin_xp_gains(difficulty, frequency, streak_before, streak_after, expected):
    assert checkin_xp_gains(difficulty, frequency, streak_before, streak_after) == expected
