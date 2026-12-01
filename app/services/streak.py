import datetime as dt
from collections import Counter

from app.models.enum import FrequencyEnum


def week_start(day: dt.date) -> dt.date:
    """Segunda-feira da semana de day; serve como identificador único da semana"""
    return day - dt.timedelta(days=day.weekday())


def daily_current_streak(checkin_dates: set[dt.date], reference_date: dt.date) -> int:
    """Dias seguidos com check-in terminando em reference_date ou no dia anterior"""
    if reference_date in checkin_dates:
        day = reference_date
    else:
        day = reference_date - dt.timedelta(days=1)
    count = 0
    while day in checkin_dates:
        count += 1
        day -= dt.timedelta(days=1)
    return count


def daily_best_streak(checkin_dates: set[dt.date]) -> int:
    """Maior sequência de dias seguidos com check-in em todo o histórico"""
    if not checkin_dates:
        return 0
    sorted_checkin_dates = sorted(checkin_dates)
    run = 1
    best = 1
    previous = sorted_checkin_dates[0]
    for day in sorted_checkin_dates[1:]:
        if day - previous == dt.timedelta(days=1):
            run += 1
        else:
            run = 1
        best = max(best, run)
        previous = day
    return best


def weekly_current_streak(
    checkin_dates: set[dt.date], weekly_goal: int, reference_date: dt.date
) -> int:
    """Semanas seguidas que bateram a meta, terminando na semana atual ou na anterior"""
    counts = Counter(week_start(day) for day in checkin_dates)
    week = week_start(reference_date)
    count = 0
    if counts[week] < weekly_goal:
        week -= dt.timedelta(days=7)
    while counts[week] >= weekly_goal:
        count += 1
        week -= dt.timedelta(days=7)
    return count


def weekly_best_streak(checkin_dates: set[dt.date], weekly_goal: int) -> int:
    """Maior sequência de semanas seguidas que bateram a meta em todo o histórico"""
    counts = Counter(week_start(day) for day in checkin_dates)
    checked_weeks = []
    for week, total in counts.items():
        if total >= weekly_goal:
            checked_weeks.append(week)
    if not checked_weeks:
        return 0
    checked_weeks = sorted(checked_weeks)
    run = 1
    best = 1
    previous = checked_weeks[0]
    for week in checked_weeks[1:]:
        if week - previous == dt.timedelta(days=7):
            run += 1
        else:
            run = 1
        best = max(run, best)
        previous = week
    return best


def completion_rate(
    checkin_dates: set[dt.date],
    frequency: FrequencyEnum,
    weekly_goal: int | None,
    created_on: dt.date,
    reference_date: dt.date,
) -> int:
    """Porcentagem (0 a 100) de cumprimento nos últimos 30 dias, a partir da criação do hábito"""
    window_start = max(reference_date - dt.timedelta(days=29), created_on)
    possible_days = (reference_date - window_start).days + 1
    checkin_done = 0
    for day in checkin_dates:
        if window_start <= day <= reference_date:
            checkin_done += 1
    if frequency == FrequencyEnum.weekly and weekly_goal is not None:
        rate = checkin_done / (weekly_goal * possible_days / 7)
    else:
        rate = checkin_done / possible_days
    rate_rounded = round(rate * 100)
    return min(rate_rounded, 100)


def checkins_this_week(checkin_dates: set[dt.date], reference_date: dt.date) -> int:
    """Total de checkins na semana"""
    current_week = week_start(reference_date)
    total = 0

    for day in checkin_dates:
        if week_start(day) == current_week:
            total += 1
    return total


def current_streak(
    checkin_dates: set[dt.date],
    frequency: FrequencyEnum,
    weekly_goal: int | None,
    reference_date: dt.date,
) -> int:
    """Dias ou semanas seguidos com check-in terminando em reference_date ou no dia anterior"""
    if frequency == FrequencyEnum.daily:
        return daily_current_streak(checkin_dates, reference_date)
    elif frequency == FrequencyEnum.weekly and weekly_goal is not None:
        return weekly_current_streak(checkin_dates, weekly_goal, reference_date)
    else:
        raise ValueError("Invalid frequency or missing weekly goal")
