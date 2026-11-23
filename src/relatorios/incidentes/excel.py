"""ETAPA 3 - SAÍDA: grava os arquivos do mês.

IMPORTANTE: este módulo NÃO altera o seu template. O template tem tabelas
dinâmicas e segmentações; o openpyxl não as preserva e elas seriam apagadas.
Por isso geramos um arquivo só com os dados do mês, nas mesmas colunas da
aba de dados do template, pronto para copiar e colar.
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter

from relatorios.incidentes.coleta import COLUNAS

FORMATO_DATA = "dd/mm/yyyy hh:mm:ss"
LARGURAS = {"Severity": 10, "Time": 20, "Recovery time": 20, "Status": 11,
            "Cliente": 22, "Host": 30, "Problem": 60, "Duration": 11}


def salvar_xlsx(df: pd.DataFrame, caminho: Path, removidos: pd.DataFrame | None = None) -> None:
    """Grava o DataFrame em .xlsx com cabeçalho, filtro e larguras ajustadas.

    Se `removidos` for informado (e não vazio), cria uma segunda aba chamada
    'Removidos' com os incidentes descartados e o motivo de cada um. Para colar
    no template, use só a aba 'Incidentes'.
    """
    caminho.parent.mkdir(parents=True, exist_ok=True)

    with pd.ExcelWriter(caminho, engine="openpyxl", datetime_format=FORMATO_DATA) as escritor:
        _escrever_aba(escritor, df[COLUNAS], "Incidentes")

        if removidos is not None and len(removidos) > 0:
            colunas = COLUNAS + ["Motivo"]
            ordenado = removidos[colunas].sort_values(["Motivo", "Time"], ascending=[True, False])
            _escrever_aba(escritor, ordenado, "Removidos")


def _escrever_aba(escritor: pd.ExcelWriter, dados: pd.DataFrame, nome_aba: str) -> None:
    """Escreve uma aba com o mesmo visual (cabeçalho azul, filtro, linha 1 congelada)."""
    dados.to_excel(escritor, sheet_name=nome_aba, index=False)
    aba = escritor.sheets[nome_aba]
    for idx, nome in enumerate(dados.columns, start=1):
        aba.column_dimensions[get_column_letter(idx)].width = LARGURAS.get(nome, 34)
        celula = aba.cell(row=1, column=idx)
        celula.font = Font(bold=True, color="FFFFFF")
        celula.fill = PatternFill("solid", fgColor="305496")
    aba.auto_filter.ref = aba.dimensions
    aba.freeze_panes = "A2"


def salvar_csv_bruto(df: pd.DataFrame, caminho: Path) -> None:
    """Guarda a coleta SEM nenhum filtro, para auditoria/reprocessamento."""
    caminho.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(caminho, index=False, encoding="utf-8-sig")  # utf-8-sig: abre bem no Excel
