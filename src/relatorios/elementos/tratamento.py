"""ETAPA 2 - TRATAMENTO: padroniza a lista para o relatório."""
from __future__ import annotations

import pandas as pd

from relatorios.nomes import limpar_nome_host

COLUNAS_FINAIS = ["Cliente", "Host", "Endereço", "Templates"]


def preparar(df: pd.DataFrame, nome_cliente: str) -> pd.DataFrame:
    """Adiciona o cliente, tira o prefixo '(Cliente)' do host e ordena por nome."""
    df = df.copy()
    df["Cliente"] = nome_cliente
    df["Host"] = df["Host"].map(limpar_nome_host)
    df = df.sort_values("Host", key=lambda s: s.str.casefold()).reset_index(drop=True)
    return df[COLUNAS_FINAIS]
