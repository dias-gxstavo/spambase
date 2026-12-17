"""Avalia o artefato servido pela API em dados externos ao treinamento."""
from pathlib import Path

import pandas as pd
import pytest
from fastapi.testclient import TestClient
from sklearn.metrics import confusion_matrix, f1_score, precision_score, recall_score

from app.main import CAMPOS, app, carregar_modelo

LIMITES = {"F1": 0.88, "Precisão": 0.90, "Revocação": 0.85}


@pytest.fixture(scope="module")
def dados():
    tabela = pd.read_csv(Path(__file__).with_name("holdout.csv"))
    alvo = tabela.pop("spam")
    assert list(tabela) == CAMPOS and alvo.value_counts().to_dict() == {0: 558, 1: 363}
    return tabela, alvo


def verificar_desempenho(real, previsto):
    vn, fp, _, _ = confusion_matrix(real, previsto, labels=[0, 1]).ravel()
    medidas = {
        "F1": f1_score(real, previsto, zero_division=0),
        "Precisão": precision_score(real, previsto, zero_division=0),
        "Revocação": recall_score(real, previsto, zero_division=0),
    }
    falhas = []
    for nome, minimo in LIMITES.items():
        valor = medidas[nome]
        print(f"{nome}: {valor:.2%}")
        if valor < minimo:
            falhas.append(f"{nome} {valor:.2%} abaixo de {minimo:.2%}")
    taxa_fp = fp / (vn + fp)
    print(f"Falsos positivos entre legítimos: {taxa_fp:.2%}")
    if taxa_fp > 0.06:
        falhas.append(f"Taxa de falsos positivos {taxa_fp:.2%} acima de 6%")
    assert not falhas, "Modelo reprovado: " + " | ".join(falhas)


def test_desempenho(dados):
    X, y = dados
    verificar_desempenho(y, carregar_modelo().predict(X))


@pytest.mark.parametrize("classe", [0, 1])
def test_rejeita_previsao_constante(dados, classe):
    _, y = dados
    with pytest.raises(AssertionError, match="Modelo reprovado"):
        verificar_desempenho(y, [classe] * len(y))


def test_integracao(dados):
    X, y = dados
    with TestClient(app) as cliente:
        assert cliente.get("/").status_code == 200
        assert cliente.get("/api/campos").json() == CAMPOS
        for classe in (0, 1):
            linha = X[y == classe].iloc[[0]]
            entrada = dict(reversed(list(linha.iloc[0].items())))
            resposta = cliente.post("/api/predicao", json={"atributos": entrada})
            assert resposta.json() == {"classe": int(cliente.app.state.modelo.predict(linha)[0])}


def test_rejeita_dados_invalidos(dados):
    X, _ = dados
    linha = X.iloc[0].to_dict()
    with TestClient(app) as cliente:
        for invalido in [{}, {**linha, CAMPOS[0]: 101}, {**linha, CAMPOS[0]: -1},
                         {**linha, CAMPOS[1]: "texto"}, {**linha, "spam": 1}]:
            resposta = cliente.post("/api/predicao", json={"atributos": invalido})
            assert resposta.status_code == 422
