import datetime as dt

# Horário de Brasília com deslocamento fixo (UTC-3).
TZ = dt.timezone(dt.timedelta(hours=-3), "America/Sao_Paulo")


def today() -> dt.date:
    """Data de hoje no horário de Brasília."""
    return dt.datetime.now(TZ).date()


def to_local_date(utc_naive: dt.datetime) -> dt.date:
    """Converte um datetime UTC sem fuso (como o SQLite grava) para a data em Brasília."""
    return utc_naive.replace(tzinfo=dt.UTC).astimezone(TZ).date()


def validate_checkin_date(
    checkin_date: dt.date, current_date: dt.date, habit_created_on: dt.date
) -> None:
    """Valida a data de um check-in. Levanta ValueError se alguma regra for violada.

    - não pode ser futura;
    - não pode ser de mais de 3 dias atrás;
    - não pode ser anterior à criação do hábito.

    `habit_created_on` deve ser a data local, já convertida com `to_local_date`.
    """
    if checkin_date > current_date:
        raise ValueError("A data do check-in não pode ser futura")
    if checkin_date < current_date - dt.timedelta(days=3):
        raise ValueError("Só é possível registrar check-ins dos últimos 3 dias")
    if checkin_date < habit_created_on:
        raise ValueError("A data do check-in é anterior à criação do hábito")
