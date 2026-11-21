from enum import StrEnum


class DifficultyEnum(StrEnum):
    easy = "easy"
    medium = "medium"
    hard = "hard"


class FrequencyEnum(StrEnum):
    daily = "daily"
    weekly = "weekly"


class XpSourceEnum(StrEnum):
    checkin = "checkin"
    streak_bonus = "streak_bonus"
    achievement = "achievement"
