# Hábitos com Streaks e Gamificação - Backend

Uma API voltada para criação e acompanhamento de hábitos, feita para pessoas que gostariam de controlar melhor os seus hábitos. Para isso foi adicionado um conceito de ganho de experiência, sequências e níveis, para estimular o acompanhamento e a evolução dos hábitos.

## Funcionalidades

- Categorias e hábitos (diários ou semanais com meta). Podemos arquivar o hábito.
- Check-ins com regras de data (hoje ou até 3 dias retroativos).
- Estatísticas por hábito: sequência atual, recorde, taxa de conclusão em 30 dias.
- Gamificação: XP por check-in feito, com conceito de multiplicação por sequência + bônus de marcos, níveis e títulos para estimular o usuário.
- Perfil do usuário com XP total e progresso para o próximo nível.

## Regras de negócio

### XP por check-in

| Dificuldade | XP Base |
| ----------- | ------- |
| Fácil       | 10      |
| Média       | 20      |
| Difícil     | 35      |

OBS: a ideia é o usuário definir a percepção de dificuldade de cada hábito.

**Multiplicador de sequência:** uma bonificação para o usuário que mantém constância. +10% a cada semana seguida (7 dias no caso de hábitos diários), até 1,5x.

### Bônus por marcos alcançados (pagos somente uma vez por sequência)

| Diário   | Semanal    | Quantidade |
| -------- | ---------- | ---------- |
| 7 dias   | 2 semanas  | +50 XP     |
| 30 dias  | 4 semanas  | +200 XP    |
| 100 dias | 14 semanas | +500 XP    |

### Níveis e Títulos

A ideia aqui é que tenha uma progressão e um aumento de dificuldade em cada nível. Sair do nível _x_ para o _x+1_ custa `100*x`.

Para cada faixa de nível criei um conceito de título para o usuário.

| Nível | Título       |
| ----- | ------------ |
| 1–4   | Iniciante    |
| 5–9   | Aprendiz     |
| 10–19 | Disciplinado |
| 20–29 | Mestre       |
| 30+   | Lenda        |

### Regras de check-in e sequência

- Data padrão: data atual (hoje) no horário de Brasília.
- Não aceita data futura, nem de mais de 3 dias atrás, nem anterior à criação do hábito.
- Somente um check-in por dia por hábito.
- Hábito arquivado não aceita check-in.
- Desfazer o check-in remove o XP dele.
- Não ter feito o check-in hoje ainda não quebra a sequência: ela só quebra quando um dia (ou, no
  semanal, uma semana) termina sem ser cumprido.

## Tecnologias

- Python 3.12+ (foi desenvolvido com Python 3.15)
- FastAPI
- SQLAlchemy 2 + SQLite
- Pydantic v2
- uv
- Ruff (lint e formatação do código)
- pytest
- GitHub Actions

## Como executar

**Pré-requisito:** Python 3.12 ou superior (desenvolvido no 3.15, testado também no 3.12).

As dependências estão no `pyproject.toml` (usado pelo uv) e no `requirements.txt` (usado pelo pip).
As duas listas têm as mesmas versões.

### Opção A — com uv (recomendado)

```bash
uv sync
uv run fastapi dev app/main.py
```

### Opção B — com pip

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
fastapi dev app/main.py
```

A API sobe em http://127.0.0.1:8000. Na primeira execução, o banco `database/db.sqlite3` é criado
com 5 categorias e um perfil iniciais. Para recomeçar do zero, apague esse arquivo.

## Documentação da API

- Swagger: http://127.0.0.1:8000/docs

| Método | Rota                                         | Descrição                                        | Status             |
| ------ | -------------------------------------------- | ------------------------------------------------ | ------------------ |
| GET    | `/categories`                                | Listar categorias                                | 200                |
| POST   | `/categories`                                | Criar categoria                                  | 201, 409, 422      |
| GET    | `/habits`                                    | Listar hábitos (filtros `active`, `category_id`) | 200, 422           |
| POST   | `/habits`                                    | Criar hábito                                     | 201, 404, 422      |
| GET    | `/habits/{habit_id}`                         | Obter hábito                                     | 200, 404           |
| PATCH  | `/habits/{habit_id}`                         | Atualizar hábito                                 | 200, 404, 422      |
| DELETE | `/habits/{habit_id}`                         | Excluir hábito (e seus check-ins)                | 204, 404           |
| GET    | `/habits/{habit_id}/stats`                   | Estatísticas do hábito                           | 200, 404           |
| POST   | `/habits/{habit_id}/checkins`                | Registrar check-in (retorna XP e nível)          | 201, 404, 409, 422 |
| GET    | `/habits/{habit_id}/checkins`                | Listar check-ins (filtro por período)            | 200, 404, 422      |
| DELETE | `/habits/{habit_id}/checkins/{checkin_date}` | Desfazer check-in                                | 204, 404, 422      |
| GET    | `/profile`                                   | Obter perfil (XP, nível, título)                 | 200, 404           |
| PUT    | `/profile`                                   | Atualizar nome do perfil                         | 200, 404, 422      |

## Estrutura do projeto

```
app/
├── main.py              # criação da API, CORS, rotas e inicialização do banco
├── database.py          # conexão com o SQLite, sessão e PRAGMA de chave estrangeira
├── models/              # tabelas do banco (SQLAlchemy)
├── schemas/             # formato dos dados de entrada e saída da API (Pydantic)
├── routers/             # rotas, uma por recurso (categorias, hábitos, check-ins, perfil)
├── services/            # regras de negócio em funções puras (sequências e gamificação)
├── utils/dates.py       # fuso de Brasília e validação das datas de check-in
└── seeds/seeds.py       # dados iniciais (categorias e perfil)
tests/                   # testes unitários (regras) e de integração (rotas)
.github/workflows/ci.yml # CI: Ruff + pytest a cada pull request
```

## Decisões técnicas

- **Integridade referencial SQLite**: através do `PRAGMA foreign_keys=ON` para cada conexão, para funcionar ON DELETE CASCADE na exclusão de uma entidade pai e limpar as entidades filhas, facilitar o cálculo de XP.
- **Fuso fixo UTC-3**: para não depender do fuso horário do servidor e evitar bugs em horário de check-in
- **XP como extrato**: os ganhos são registrados na tabela `xp_events`, com isso o total é a soma desses registros. Se for desfeito um check-in os ganhos são apagados e dessa maneira o total se corrige sozinho.
- **Regras de negócio em funções puras**: Para poder reaproveitar algumas funções em várias rotas e termos testes unitários para cada uma dessas funções.
- **Somente números inteiros no cálculo de XP**: evita erros de arredondamento de `float`

## Testes

```bash
uv run pytest -q        # ou: python -m pytest -q (opção B, depois de pip install pytest)
uv run ruff check .
```

O CI (GitHub Actions) roda o Ruff e os testes a cada pull request para a `master`.

## Frontend

A interface que consome esta API está no repositório [mvp_frontend](https://github.com/akalawatis/mvp_frontend). Com a API rodando em http://127.0.0.1:8000, basta abrir o `index.html` do front no navegador.
