"""Service web. Usage : uvicorn src.api:app"""

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from src.generate import Answer
from src.pipeline import ask
from src.retrieve import Retriever

log = logging.getLogger("uvicorn.error")


class Question(BaseModel):
    question: str = Field(min_length=3, max_length=500)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    app.state.retriever = Retriever()  # échoue au démarrage, pas à la première question
    yield


app = FastAPI(title="Assistant paie belge", lifespan=lifespan)


@app.get("/healthz")
def healthz(request: Request) -> dict:
    return {"status": "ok", "chunks": len(request.app.state.retriever.chunks)}


# Fonction synchrone exprès : FastAPI l'exécute à part, sans bloquer les autres requêtes.
@app.post("/ask")
def post_ask(body: Question, request: Request) -> Answer:
    try:
        return ask(body.question, request.app.state.retriever)
    except Exception as error:  # modèle arrêté, trop lent ou réponse illisible
        log.exception("échec de /ask")
        raise HTTPException(502, "Le modèle n'a pas donné de réponse exploitable.") from error


@app.get("/", include_in_schema=False)
def home() -> FileResponse:
    return FileResponse(Path(__file__).with_name("index.html"))
