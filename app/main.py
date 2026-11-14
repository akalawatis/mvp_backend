from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app import models  # noqa: F401
from app.database import DB_DIR, Base, SessionLocal, engine
from app.seeds.seeds import populate_categories


@asynccontextmanager
async def lifespan(app: FastAPI):
    DB_DIR.mkdir(parents=True, exist_ok=True)
    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        populate_categories(db)
    yield


app = FastAPI(
    title="MVP Backend",
    description="API para o MVP Backend",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])


@app.get(
    "/",
    summary="Rota de teste",
    description="Rota de teste para verificar se a API está funcionando",
)
def root() -> dict[str, str]:
    return {"message": "API funcionando!"}
