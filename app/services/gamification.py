import math
from dataclasses import dataclass

from app.models.enum import DifficultyEnum, FrequencyEnum, XpSourceEnum

BASE_XP_PER_DIFFICULTY = {
    DifficultyEnum.easy: 10,
    DifficultyEnum.medium: 20,
    DifficultyEnum.hard: 35,
}

TITLES_BY_LEVEL = [
    (30, "Lenda"),
    (20, "Mestre"),
    (10, "Disciplinado"),
    (5, "Aprendiz"),
    (1, "Iniciante"),
]

# Bônus de XP por marco de streak cruzado. Diário em dias, semanal em semanas.
# Ex.: chegar a 7 dias seguidos rende +50; chegar a 2 semanas seguidas também.
XP_BONUS_PER_FREQUENCY = {
    FrequencyEnum.daily: {7: 50, 30: 200, 100: 500},
    FrequencyEnum.weekly: {2: 50, 4: 200, 14: 500},
}

# Unidade do streak usada na descrição do bônus.
STREAK_UNIT = {
    FrequencyEnum.daily: "dias seguidos",
    FrequencyEnum.weekly: "semanas seguidas",
}


@dataclass(frozen=True)
class XpGain:
    source: XpSourceEnum
    points: int
    description: str


def base_xp(difficulty: DifficultyEnum) -> int:
    """XP base de um check-in, conforme a dificuldade do hábito"""
    return BASE_XP_PER_DIFFICULTY[difficulty]


def xp_to_reach_level(level: int) -> int:
    """XP total acumulado necessário para chegar a um nível"""
    return 50 * level * (level - 1)


def level_from_xp(xp: int) -> int:
    """Nível correspondente ao XP total acumulado (mínimo 1)"""
    return (1 + math.isqrt(1 + 8 * xp // 100)) // 2


def title_for_level(level: int) -> str:
    """Título do perfil conforme o nível"""
    for lvl, title in TITLES_BY_LEVEL:
        if lvl <= level:
            return title
    raise ValueError("O nível deve ser no mínimo 1")


def level_progress(xp: int) -> tuple[int, int]:
    """(XP já ganho dentro do nível atual, XP total que o nível atual exige)"""
    level = level_from_xp(xp)
    return (
        xp - xp_to_reach_level(level),
        xp_to_reach_level(level + 1) - xp_to_reach_level(level),
    )


def multiplier_percent(streak: int, frequency: FrequencyEnum) -> int:
    """Multiplicador em porcentagem (100 a 150), conforme o streak e a frequência do hábito"""
    if frequency == FrequencyEnum.weekly:
        return 100 + min(streak, 5) * 10
    else:
        return 100 + min(streak // 7, 5) * 10


def apply_multiplier(base: int, percent: int) -> int:
    """Aplica o multiplicador em porcentagem ao XP, arredondando o .5 para cima"""
    return (base * percent + 50) // 100


def crossed_milestones(
    streak_before: int, streak_after: int, frequency: FrequencyEnum
) -> list[int]:
    """Marcos que o hábito cruzou neste check-in (antes < marco <= depois), em ordem crescente"""
    milestones_of_habit = XP_BONUS_PER_FREQUENCY[frequency]

    milestones = sorted(milestones_of_habit.keys())
    crossed = []
    for milestone in milestones:
        if streak_before < milestone <= streak_after:
            crossed.append(milestone)
    return crossed


def checkin_xp_gains(
    difficulty: DifficultyEnum, frequency: FrequencyEnum, streak_before: int, streak_after: int
) -> list[XpGain]:
    """Ganhos de XP de um check-in: o do próprio check-in e um bônus por marco cruzado.

    O multiplicador usa o streak depois do check-in; os marcos usam o antes e o depois.
    """
    percent_multiplier = multiplier_percent(streak_after, frequency)
    gains = []
    checkin_xp_points = apply_multiplier(base_xp(difficulty), percent_multiplier)
    # 110 → "1,1x", com conta inteira para não depender de float
    multiplier_text = f"{percent_multiplier // 100},{percent_multiplier % 100 // 10}x"
    checkin_xp = XpGain(
        source=XpSourceEnum.checkin,
        points=checkin_xp_points,
        description=f"Check-in ({multiplier_text})",
    )
    gains.append(checkin_xp)
    for milestone in crossed_milestones(streak_before, streak_after, frequency):
        milestone_xp_points = XP_BONUS_PER_FREQUENCY[frequency][milestone]
        milestone_xp = XpGain(
            source=XpSourceEnum.streak_bonus,
            points=milestone_xp_points,
            description=f"Marco de {milestone} {STREAK_UNIT[frequency]}",
        )
        gains.append(milestone_xp)
    return gains
