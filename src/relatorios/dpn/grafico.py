"""Gráfico de barras: SLI de cada serviço contra a meta."""
from __future__ import annotations

import math

import pandas as pd
from openpyxl import Workbook
from openpyxl.chart import BarChart, Reference

from relatorios.dpn.tratamento import COLUNAS_FINAIS


def adicionar_grafico(wb: Workbook, df: pd.DataFrame, nome_aba_dados: str) -> None:
    """Cria a aba 'Gráfico' com barras horizontais (SLI x Meta) por serviço."""
    if df.empty:
        return
    dados = wb[nome_aba_dados]
    aba = wb.create_sheet("Gráfico")

    col_servico = COLUNAS_FINAIS.index("Serviço") + 1
    col_meta = COLUNAS_FINAIS.index("Meta (%)") + 1
    col_sli = COLUNAS_FINAIS.index("SLI (%)") + 1
    ultima = len(df) + 1  # linha 1 é o cabeçalho

    grafico = BarChart()
    grafico.type = "bar"                      # barras horizontais (nomes longos cabem melhor)
    grafico.title = "SLI por serviço x meta"
    grafico.add_data(Reference(dados, min_col=col_sli, min_row=1, max_row=ultima), titles_from_data=True)
    grafico.add_data(Reference(dados, min_col=col_meta, min_row=1, max_row=ultima), titles_from_data=True)
    grafico.set_categories(Reference(dados, min_col=col_servico, min_row=2, max_row=ultima))

    # Eixo começa perto do menor valor, senão todas as barras parecem iguais (99,9 vs 100)
    menor = min(df["SLI (%)"].min(), df["Meta (%)"].min())
    grafico.y_axis.scaling.min = max(0, math.floor(menor - 0.5))
    grafico.y_axis.scaling.max = 100
    grafico.y_axis.title = "%"
    grafico.x_axis.delete = False             # sem isto o Excel novo esconde os eixos
    grafico.y_axis.delete = False
    grafico.height = max(9, 0.8 * len(df) + 4)
    grafico.width = 26
    aba.add_chart(grafico, "A1")
