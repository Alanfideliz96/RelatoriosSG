"""ETAPA 1 - COLETA: lê o resultado dos SLAs no Zabbix.

Equivale ao menu  Services > SLA report.  Usa dois métodos da API:
  - sla.get     -> dados do SLA (meta/SLO, período, fuso)
  - sla.getsli  -> o resultado (SLI) de cada serviço no período
"""
from __future__ import annotations

from datetime import datetime
from zoneinfo import ZoneInfo

import pandas as pd

from relatorios.datas import FUSO, epoch_para_datetime, intervalo_do_mes

# Valor do campo "period" do SLA no Zabbix: 0=diário 1=semanal 2=mensal 3=trimestral 4=anual
PERIODO_MENSAL = "2"

COLUNAS_BRUTAS = [
    "SLA", "serviceid", "Serviço", "periodo_inicio", "periodo_fim",
    "meta", "sli", "uptime_seg", "downtime_seg", "error_budget_seg", "paradas_excluidas",
]


def buscar_sli(zabbix, nomes_sla: list[str] | tuple[str, ...], mes: str) -> pd.DataFrame:
    """Devolve uma linha por (SLA, serviço) com o resultado do mês 'AAAA-MM'."""
    intervalo_do_mes(mes)  # só para validar o formato do mês com uma mensagem amigável

    linhas = []
    for nome in nomes_sla:
        slas = zabbix.chamar("sla.get", output="extend", filter={"name": [nome]})
        if not slas:
            raise ValueError(f"SLA não encontrado no Zabbix: '{nome}'")
        sla = slas[0]

        if str(sla.get("period")) != PERIODO_MENSAL:
            raise ValueError(
                f"O SLA '{nome}' não é mensal (period={sla.get('period')}). "
                "Este relatório só trata SLAs com período mensal."
            )

        # O mês precisa começar no fuso do próprio SLA, senão os períodos "desalinham".
        inicio = _inicio_do_mes(mes, sla.get("timezone"))
        resposta = zabbix.chamar("sla.getsli", slaid=sla["slaid"], period_from=inicio, periods=1)
        if not resposta.get("periods"):
            raise ValueError(f"O SLA '{nome}' não devolveu nenhum período para {mes}.")

        nomes_servicos = _nomes_dos_servicos(zabbix, resposta["serviceids"])

        # resposta["sli"][i][j] = período i, serviço j (mesma ordem das listas acima)
        for i, periodo in enumerate(resposta["periods"]):
            for j, service_id in enumerate(resposta["serviceids"]):
                item = resposta["sli"][i][j]
                linhas.append(
                    {
                        "SLA": sla["name"],
                        "serviceid": service_id,
                        "Serviço": nomes_servicos.get(service_id, f"(serviço {service_id})"),
                        "periodo_inicio": epoch_para_datetime(periodo["period_from"]),
                        # period_to é o INÍCIO do período seguinte; tiramos 1s para mostrar 23:59:59
                        "periodo_fim": epoch_para_datetime(int(periodo["period_to"]) - 1),
                        "meta": float(sla["slo"]),
                        "sli": float(item["sli"]),
                        "uptime_seg": int(item["uptime"]),
                        "downtime_seg": int(item["downtime"]),
                        "error_budget_seg": int(item["error_budget"]),
                        "paradas_excluidas": len(item.get("excluded_downtimes", [])),
                    }
                )

    return pd.DataFrame(linhas, columns=COLUNAS_BRUTAS)


def _inicio_do_mes(mes: str, fuso_nome: str | None) -> int:
    """Epoch das 00:00 do dia 1º, no fuso do SLA (ou Brasília se o fuso for desconhecido)."""
    try:
        fuso = ZoneInfo(fuso_nome) if fuso_nome else FUSO
    except Exception:  # fuso inválido/ausente (ex.: "System default")
        fuso = FUSO
    ano, num = (int(p) for p in mes.split("-"))
    return int(datetime(ano, num, 1, tzinfo=fuso).timestamp())


def _nomes_dos_servicos(zabbix, ids: list[str]) -> dict[str, str]:
    if not ids:
        return {}
    servicos = zabbix.chamar("service.get", output=["serviceid", "name"], serviceids=ids)
    return {s["serviceid"]: s["name"] for s in servicos}
