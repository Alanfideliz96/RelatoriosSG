"""Funções auxiliares para trabalhar com meses e datas.

O Zabbix guarda horários como "epoch" (segundos desde 1970, em UTC).
Aqui convertemos de/para o fuso de Brasília para o relatório sair com o
horário que o cliente espera ver.
"""
from __future__ import annotations

from datetime import date, datetime
from zoneinfo import ZoneInfo

FUSO = ZoneInfo("America/Sao_Paulo")


def mes_anterior(hoje: date | None = None) -> str:
    """Devolve o mês anterior no formato 'AAAA-MM' (ex.: 2026-09)."""
    hoje = hoje or date.today()
    ano, mes = hoje.year, hoje.month - 1
    if mes == 0:  # estamos em janeiro -> mês anterior é dezembro do ano passado
        ano, mes = ano - 1, 12
    return f"{ano:04d}-{mes:02d}"


def intervalo_do_mes(mes: str) -> tuple[int, int]:
    """Converte 'AAAA-MM' em (inicio, fim) como epoch do Zabbix.

    O 'fim' é o último segundo do mês (inclusivo).
    """
    try:
        ano_txt, mes_txt = mes.split("-")
        ano, num = int(ano_txt), int(mes_txt)
        inicio = datetime(ano, num, 1, tzinfo=FUSO)
    except ValueError:
        raise ValueError(f"Mês inválido: '{mes}'. Use o formato AAAA-MM, ex.: 2026-09") from None

    # Primeiro dia do mês seguinte (trata a virada de dezembro -> janeiro)
    proximo = datetime(ano + (num == 12), 1 if num == 12 else num + 1, 1, tzinfo=FUSO)
    return int(inicio.timestamp()), int(proximo.timestamp()) - 1


def epoch_para_datetime(epoch: int) -> datetime:
    """Epoch -> datetime SEM fuso (o Excel não aceita datetimes com fuso)."""
    return datetime.fromtimestamp(int(epoch), FUSO).replace(tzinfo=None)
