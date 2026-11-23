"""ETAPA 1 - COLETA: lista os hosts monitorados do Host Group no Zabbix.

ATENÇÃO: o Zabbix não guarda histórico da lista de hosts. A coleta mostra
os hosts como estão NO MOMENTO em que o script roda.
"""
from __future__ import annotations

import pandas as pd

from relatorios.zabbix_util import buscar_id_grupo

COLUNAS_BRUTAS = ["hostid", "Host", "Nome técnico", "Endereço", "Templates"]


def buscar_hosts(zabbix, host_group: str) -> pd.DataFrame:
    """Devolve um DataFrame com os hosts monitorados (ativos) do Host Group."""
    group_id = buscar_id_grupo(zabbix, host_group)

    hosts = zabbix.chamar(
        "host.get",
        output=["hostid", "host", "name"],
        groupids=[group_id],
        monitored_hosts=True,                 # só hosts ativos (desabilitados ficam de fora)
        selectInterfaces=["ip", "dns", "useip", "main"],
        selectParentTemplates=["name"],       # templates ligados ao host
        sortfield=["name"],
    )

    linhas = [
        {
            "hostid": h["hostid"],
            "Host": h["name"],               # nome visível (o mesmo que aparece nos incidentes)
            "Nome técnico": h["host"],
            "Endereço": _endereco_principal(h.get("interfaces", [])),
            "Templates": ", ".join(sorted(t["name"] for t in h.get("parentTemplates", []))),
        }
        for h in hosts
    ]
    return pd.DataFrame(linhas, columns=COLUNAS_BRUTAS)


def _endereco_principal(interfaces: list[dict]) -> str:
    """IP (ou DNS) da interface principal do host; vazio se não houver interface."""
    if not interfaces:
        return ""
    # Prefere a interface marcada como principal (main == "1"); senão, a primeira.
    principal = next((i for i in interfaces if str(i.get("main")) == "1"), interfaces[0])
    if str(principal.get("useip")) == "1":
        return principal.get("ip", "")
    return principal.get("dns", "")
