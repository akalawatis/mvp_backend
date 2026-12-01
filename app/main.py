from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app import models  # noqa: F401
from app.database import DB_DIR, Base, SessionLocal, engine
from app.routers import category, checkin, habit, profile
from app.seeds.seeds import populate_categories, populate_profile


@asynccontextmanager
async def lifespan(app: FastAPI):
    DB_DIR.mkdir(parents=True, exist_ok=True)
    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        populate_categories(db)
        populate_profile(db)
    yield


app = FastAPI(
    title="MVP Desenvolvimento FullStack Basico - Backend",
    description="API para o MVP Desenvolvimento FullStack Basico",
    version="0.1.0",
    lifespan=lifespan,
    openapi_tags=[
        {"name": "categories", "description": "CRUD de categorias"},
        {"name": "habits", "description": "CRUD de hábitos"},
        {"name": "checkins", "description": "CRUD de checkins"},
        {"name": "profile", "description": "Perfil do usuário: XP, nível e título"},
    ],
)

app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])
app.include_router(category.router)
app.include_router(habit.router)
app.include_router(checkin.router)
app.include_router(profile.router)


@app.get(
    "/",
    summary="Rota de teste",
    description="Rota de teste para verificar se a API está funcionando",
)
def root() -> dict[str, str]:
    return {"message": "API funcionando!"}
