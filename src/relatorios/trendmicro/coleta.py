"""ETAPA 1 - COLETA: lista os endpoints gerenciados (Security Agents) do cliente.

Equivale a: Directories > User/Endpoints. Cada cliente tem o seu console, então a
lista que a API devolve já é só desse cliente.

ATENÇÃO: é uma foto do momento em que o script roda (o console não guarda histórico da lista).
"""
from __future__ import annotations

import pandas as pd

CAMINHO_AGENTES = "/WebApp/API/AgentResource/ProductAgents"


def buscar_agentes(apex) -> pd.DataFrame:
    """Devolve um DataFrame com todos os campos que a API entregou, uma linha por endpoint."""
    resposta = apex.chamar("GET", CAMINHO_AGENTES)
    itens = resposta.get("result_content")
    if itens is None:
        raise ValueError("A resposta do Apex Central não trouxe 'result_content'.")
    df = pd.DataFrame(itens)
    # 'capabilities' vem como lista; vira texto para caber numa célula/CSV
    if "capabilities" in df.columns:
        df["capabilities"] = df["capabilities"].map(lambda v: ";".join(v) if isinstance(v, list) else v)
    return df
