"""ETAPA 1 - COLETA: busca os incidentes do mês no Zabbix.

Equivale a: Problems > History > Host Group > severidades Warning e High.
Aqui NÃO filtramos duração nem exclusões; só buscamos e organizamos os dados.
"""
from __future__ import annotations

import time

import pandas as pd

from relatorios.datas import epoch_para_datetime, intervalo_do_mes
from relatorios.zabbix_util import buscar_id_grupo

# No Zabbix: 2 = Warning, 4 = High
SEVERIDADES = {2: "Warning", 4: "High"}

# Colunas na MESMA ordem do template "Relatório de Incidentes".
# "Cliente" fica em branco aqui; é preenchida na etapa de tratamento.
COLUNAS = ["Severity", "Time", "Recovery time", "Status", "Cliente", "Host", "Problem", "Duration"]


def buscar_incidentes(zabbix, host_group: str, mes: str) -> pd.DataFrame:
    """Devolve um DataFrame com os incidentes do host group no mês 'AAAA-MM'.

    `zabbix` é um ZabbixClient (ou qualquer objeto com o método `chamar`,
    o que facilita testar com dados falsos).
    """
    inicio, fim = intervalo_do_mes(mes)

    # 1) Descobrir o ID do Host Group a partir do nome
    group_id = buscar_id_grupo(zabbix, host_group)

    # 2) Eventos de "problema" (value=1) no período, já com o nome do host
    eventos = zabbix.chamar(
        "event.get",
        output=["eventid", "clock", "name", "severity", "r_eventid"],
        source=0,        # 0 = eventos gerados por triggers
        object=0,        # 0 = trigger
        value=1,         # 1 = PROBLEM (abertura do incidente)
        groupids=[group_id],
        time_from=inicio,
        time_till=fim,
        selectHosts=["name"],
        sortfield=["clock"],
        sortorder="DESC",
    )

    # Filtro de severidade feito aqui também, por segurança entre versões do Zabbix
    eventos = [e for e in eventos if int(e["severity"]) in SEVERIDADES]

    recuperacoes = _buscar_recuperacoes(zabbix, eventos)
    agora = int(time.time())

    linhas = []
    for e in eventos:
        abertura = int(e["clock"])
        r_id = e.get("r_eventid", "0")
        recuperou = r_id != "0" and r_id in recuperacoes
        fechamento = recuperacoes[r_id] if recuperou else None

        linhas.append(
            {
                "Severity": SEVERIDADES[int(e["severity"])],
                "Time": epoch_para_datetime(abertura),
                "Recovery time": epoch_para_datetime(fechamento) if recuperou else pd.NaT,
                "Status": "RESOLVED" if recuperou else "PROBLEM",
                "Cliente": "",
                "Host": ", ".join(h["name"] for h in e.get("hosts", [])),
                "Problem": e["name"],
                "Duration": "",
                # Coluna interna (não vai pro Excel): usada para filtrar/formatar.
                # Se o incidente ainda está aberto, conta até agora.
                "duracao_seg": (fechamento or agora) - abertura,
            }
        )

    return pd.DataFrame(linhas, columns=COLUNAS + ["duracao_seg"])


def _buscar_recuperacoes(zabbix, eventos: list[dict]) -> dict[str, int]:
    """Mapeia id do evento de recuperação -> horário (epoch) em que ele ocorreu."""
    ids = sorted({e["r_eventid"] for e in eventos if e.get("r_eventid", "0") != "0"})
    horarios: dict[str, int] = {}
    for i in range(0, len(ids), 500):  # em lotes, para não estourar o tamanho da requisição
        lote = ids[i : i + 500]
        for ev in zabbix.chamar("event.get", output=["eventid", "clock"], eventids=lote):
            horarios[ev["eventid"]] = int(ev["clock"])
    return horarios
