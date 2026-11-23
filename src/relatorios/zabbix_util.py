"""Consultas do Zabbix que mais de um relatório usa."""


def buscar_id_grupo(zabbix, nome_grupo: str) -> str:
    """Devolve o ID do Host Group a partir do nome exato."""
    grupos = zabbix.chamar("hostgroup.get", output=["groupid", "name"], filter={"name": [nome_grupo]})
    if not grupos:
        raise ValueError(f"Host Group não encontrado no Zabbix: '{nome_grupo}'")
    return grupos[0]["groupid"]
