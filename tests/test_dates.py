import datetime as dt

import pytest

from app.utils.dates import validate_checkin_date

# "Hoje" fixo dos testes, para o resultado não depender do dia em que rodam.
REF = dt.date(2026, 11, 18)
OLD_HABIT_DATE = REF - dt.timedelta(days=10)


@pytest.mark.parametrize(
    ("checkin_date", "habit_created_on"),
    [
        (REF, OLD_HABIT_DATE),  # hoje: o caminho feliz
        (REF - dt.timedelta(days=3), OLD_HABIT_DATE),  # limite: 3 dias atrás ainda pode
        (REF - dt.timedelta(days=2), REF - dt.timedelta(days=2)),  # limite: no dia da criação
    ],
)
def test_valid_dates(checkin_date, habit_created_on):
    # Sem assert: se a função levantar ValueError, o pytest já marca o teste como falho.
    validate_checkin_date(checkin_date, REF, habit_created_on)


@pytest.mark.parametrize(
    ("checkin_date", "habit_created_on", "message"),
    [
        # limite da regra 2: 4 dias atrás já não pode
        (REF - dt.timedelta(days=4), OLD_HABIT_DATE, "últimos 3 dias"),
        # limite da regra 1: amanhã já é futuro
        (REF + dt.timedelta(days=1), OLD_HABIT_DATE, "futura"),
        # regra 3: dentro da janela de 3 dias, mas antes de o hábito existir
        (REF - dt.timedelta(days=2), REF - dt.timedelta(days=1), "anterior à criação"),
        # viola as regras 2 e 3 ao mesmo tempo: sai a mensagem da regra 2 porque o if dela
        # vem antes. Se a ordem dos if mudar, a mensagem para o usuário muda e este teste avisa.
        (REF - dt.timedelta(days=5), REF - dt.timedelta(days=1), "últimos 3 dias"),
    ],
)
def test_invalid_dates(checkin_date, habit_created_on, message):
    with pytest.raises(ValueError, match=message):
        validate_checkin_date(checkin_date, REF, habit_created_on)
