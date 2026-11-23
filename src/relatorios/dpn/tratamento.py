"""ETAPA 2 - TRATAMENTO: deixa os números legíveis para o relatório."""
from __future__ import annotations

import pandas as pd

from relatorios.nomes import limpar_nome_host

COLUNAS_FINAIS = [
    "Cliente", "SLA", "Serviço", "Período início", "Período fim",
    "Meta (%)", "SLI (%)", "Meta atingida",
    "Disponibilidade", "Indisponibilidade", "Indisponibilidade (min)",
    "Orçamento de erro restante", "Paradas excluídas",
]


def formatar_hms(segundos: int) -> str:
    """Segundos -> '2h 05m 09s'. Aceita negativos (ex.: orçamento de erro estourado)."""
    sinal = "-" if segundos < 0 else ""
    segundos = abs(int(segundos))
    horas, resto = divmod(segundos, 3600)
    minutos, segs = divmod(resto, 60)
    return f"{sinal}{horas}h {minutos:02d}m {segs:02d}s"


def preparar(df: pd.DataFrame, nome_cliente: str) -> pd.DataFrame:
    """Renomeia, calcula 'Meta atingida', formata tempos e ordena."""
    out = pd.DataFrame()
    out["Cliente"] = [nome_cliente] * len(df)
    out["SLA"] = df["SLA"].values
    # Se o serviço vier com o prefixo '(Cliente)', tira como fazemos com os hosts.
    out["Serviço"] = df["Serviço"].map(limpar_nome_host).values
    out["Período início"] = df["periodo_inicio"].values
    out["Período fim"] = df["periodo_fim"].values
    out["Meta (%)"] = df["meta"].values
    out["SLI (%)"] = df["sli"].values
    out["Meta atingida"] = ["Sim" if sli >= meta else "Não" for sli, meta in zip(df["sli"], df["meta"])]
    out["Disponibilidade"] = df["uptime_seg"].map(formatar_hms).values
    out["Indisponibilidade"] = df["downtime_seg"].map(formatar_hms).values
    out["Indisponibilidade (min)"] = (df["downtime_seg"] / 60).round(2).values
    out["Orçamento de erro restante"] = df["error_budget_seg"].map(formatar_hms).values
    out["Paradas excluídas"] = df["paradas_excluidas"].values

    # Piores primeiro (menor SLI), depois por nome do serviço
    out = out.sort_values(["SLI (%)", "Serviço"], key=lambda s: s.str.casefold() if s.dtype == object else s)
    return out.reset_index(drop=True)[COLUNAS_FINAIS]
