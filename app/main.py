from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(
    title="MVP Backend",
    description="API para o MVP Backend",
    version="0.1.0",
)


app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])


@app.get(
    "/",
    summary="Rota de teste",
    description="Rota de teste para verificar se a API está funcionando",
)
def root() -> dict[str, str]:
    return {"message": "API funcionando!"}
