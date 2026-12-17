"""Serviço de inferência. O treinamento ocorre exclusivamente no notebook."""
import json
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Annotated

import joblib
import pandas as pd
from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field

BASE = Path(__file__).resolve().parent
CAMPOS = json.loads((BASE / "campos.json").read_text(encoding="utf-8"))
Numero = Annotated[float, Field(strict=True, ge=0, le=100_000, allow_inf_nan=False)]


class Entrada(BaseModel):
    model_config = ConfigDict(extra="forbid")
    atributos: dict[str, Numero] = Field(min_length=57, max_length=57)


def carregar_modelo():
    modelo = joblib.load(BASE / "spambase.joblib")
    if list(modelo.feature_names_in_) != CAMPOS or list(modelo.classes_) != [0, 1]:
        raise ValueError("Modelo incompatível com os campos ou classes do Spambase.")
    return modelo


@asynccontextmanager
async def ciclo_de_vida(app: FastAPI):
    app.state.modelo = carregar_modelo()
    yield


app = FastAPI(title="Filtro de spam", lifespan=ciclo_de_vida)
app.mount("/static", StaticFiles(directory=BASE / "static"), name="static")


@app.exception_handler(RequestValidationError)
async def entrada_invalida(request: Request, exc: RequestValidationError):
    return JSONResponse({"detail": "Informe 57 atributos numéricos válidos."}, 422)


@app.get("/")
def inicio():
    return FileResponse(BASE / "static" / "index.html")


@app.get("/api/campos")
def campos() -> list[str]:
    return CAMPOS


@app.post("/api/predicao")
def prever(entrada: Entrada, request: Request) -> dict[str, int]:
    atributos = entrada.atributos
    if atributos.keys() != set(CAMPOS):
        raise HTTPException(422, "Campos incompatíveis com o Spambase.")
    valores = [atributos[nome] for nome in CAMPOS]
    media, maior, total = valores[-3:]
    if (max(valores[:54]) > 100 or not media <= maior <= total
            or not maior.is_integer() or not total.is_integer()):
        raise HTTPException(422, "Verifique percentuais e contagens de maiúsculas.")
    amostra = pd.DataFrame([valores], columns=CAMPOS)
    classe = request.app.state.modelo.predict(amostra)[0]
    return {"classe": int(classe)}
