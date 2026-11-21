import math

from app.models.enum import DifficultyEnum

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
