"""ETAPA 2 - TRATAMENTO: as regras de negócio do relatório.

Cada função faz UMA coisa e devolve o DataFrame tratado + quantos
incidentes foram removidos. Assim, no final, o relatório mostra
exatamente o que foi descartado e por quê (útil para auditoria).
"""
from __future__ import annotations

import pandas as pd

from relatorios.nomes import limpar_nome_host  # noqa: F401  (também usada aqui)


def formatar_duracao(segundos: int) -> str:
    """Segundos -> texto no estilo do Zabbix (ex.: '29s', '10m', '1h 5m').

    Mostra no máximo as duas maiores unidades, como o Zabbix faz.
    """
    segundos = int(segundos)
    if segundos <= 0:
        return "0s"
    dias, resto = divmod(segundos, 86400)
    horas, resto = divmod(resto, 3600)
    minutos, segs = divmod(resto, 60)
    partes = [f"{v}{u}" for v, u in ((dias, "d"), (horas, "h"), (minutos, "m"), (segs, "s")) if v]
    return " ".join(partes[:2])


def separar_curtos(df: pd.DataFrame, minutos: int) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Separa os incidentes com duração menor que `minutos`.

    Devolve (mantidos, removidos). Os removidos ganham a coluna 'Motivo',
    para você conseguir ver exatamente o que foi descartado e por quê.
    """
    curto = df["duracao_seg"] < minutos * 60
    removidos = df[curto].copy()
    removidos["Motivo"] = f"Duração menor que {minutos} min"
    return df[~curto].copy(), removidos


def separar_por_regras(
    df: pd.DataFrame, regras: list[dict]
) -> tuple[pd.DataFrame, pd.DataFrame, dict[str, int]]:
    """Separa os incidentes 'não relevantes' conforme config/exclusoes.yaml.

    Devolve (mantidos, removidos, contagem). 'contagem' é {motivo: quantidade}
    e 'removidos' traz a coluna 'Motivo' com a regra que removeu cada linha.
    As regras são aplicadas em ordem: uma linha é contada só na primeira que casar.
    """
    contagem: dict[str, int] = {}
    partes = []
    for regra in regras:
        casou = _casa_regra(df, regra)
        motivo = regra.get("motivo", str(regra))
        contagem[motivo] = contagem.get(motivo, 0) + int(casou.sum())
        if casou.any():
            removida = df[casou].copy()
            removida["Motivo"] = motivo
            partes.append(removida)
        df = df[~casou]  # fica só com quem NÃO casou
    removidos = pd.concat(partes) if partes else df.iloc[0:0].assign(Motivo="")
    return df.copy(), removidos, contagem


def remover_curtos(df: pd.DataFrame, minutos: int) -> tuple[pd.DataFrame, int]:
    """Versão simples de separar_curtos: devolve só os mantidos e a quantidade removida."""
    mantidos, removidos = separar_curtos(df, minutos)
    return mantidos, len(removidos)


def aplicar_exclusoes(df: pd.DataFrame, regras: list[dict]) -> tuple[pd.DataFrame, dict[str, int]]:
    """Versão simples de separar_por_regras: devolve só os mantidos e a contagem."""
    mantidos, _, contagem = separar_por_regras(df, regras)
    return mantidos, contagem


def _casa_regra(df: pd.DataFrame, regra: dict) -> pd.Series:
    """Máscara (True/False por linha) de quem casa com TODOS os filtros da regra."""
    casou = pd.Series(True, index=df.index)
    if "cliente" in regra:
        casou &= df["Cliente"].str.casefold() == regra["cliente"].casefold()
    if "host" in regra:
        casou &= df["Host"].str.casefold() == regra["host"].casefold()
    if "problem_contem" in regra:
        casou &= df["Problem"].str.contains(regra["problem_contem"], case=False, regex=False)
    return casou


def preencher_cliente_e_duracao(df: pd.DataFrame, nome_cliente: str) -> pd.DataFrame:
    """Preenche a coluna Cliente e o texto da coluna Duration."""
    df = df.copy()
    df["Cliente"] = nome_cliente
    df["Host"] = df["Host"].map(limpar_nome_host)
    df["Duration"] = df["duracao_seg"].map(formatar_duracao)
    return df
