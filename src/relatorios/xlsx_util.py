"""Gravação de planilhas simples (tabela + aba de informações).

Usado pelos relatórios que só precisam de uma tabela bem formatada.
"""
from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter


def salvar_tabela(
    df: pd.DataFrame,
    caminho: Path,
    nome_aba: str,
    larguras: dict[str, int] | None = None,
    info: dict[str, str] | None = None,
    formatos: dict[str, str] | None = None,
    pos_processar: Callable[[Workbook], None] | None = None,
) -> None:
    """Grava `df` em .xlsx com cabeçalho colorido, filtro e primeira linha congelada.

    `info` (opcional) vira uma segunda aba "Informações" com pares campo/valor.
    `formatos` (opcional) aplica formato numérico por coluna, ex.: {"SLI (%)": "0.000"}.
    `pos_processar` (opcional) recebe o arquivo aberto para você adicionar
    gráficos ou outras abas antes de salvar.
    """
    caminho.parent.mkdir(parents=True, exist_ok=True)
    larguras = larguras or {}

    with pd.ExcelWriter(caminho, engine="openpyxl") as escritor:
        df.to_excel(escritor, sheet_name=nome_aba, index=False)
        aba = escritor.sheets[nome_aba]

        for idx, nome in enumerate(df.columns, start=1):
            aba.column_dimensions[get_column_letter(idx)].width = larguras.get(nome, 20)
            celula = aba.cell(row=1, column=idx)
            celula.font = Font(bold=True, color="FFFFFF")
            celula.fill = PatternFill("solid", fgColor="305496")

        aba.auto_filter.ref = aba.dimensions
        aba.freeze_panes = "A2"

        for idx, nome in enumerate(df.columns, start=1):
            if formatos and nome in formatos:
                for linha in range(2, aba.max_row + 1):
                    aba.cell(row=linha, column=idx).number_format = formatos[nome]

        if info:
            pd.DataFrame({"Campo": list(info), "Valor": list(info.values())}).to_excel(
                escritor, sheet_name="Informações", index=False
            )
            aba_info = escritor.sheets["Informações"]
            aba_info.column_dimensions["A"].width = 26
            aba_info.column_dimensions["B"].width = 40
            for c in aba_info[1]:
                c.font = Font(bold=True)

        if pos_processar:
            pos_processar(escritor.book)
