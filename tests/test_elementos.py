from relatorios.elementos import coleta, tratamento


class ZabbixFalso:
    def chamar(self, metodo, **p):
        if metodo == "hostgroup.get":
            return [{"groupid": "7", "name": "A"}]
        assert metodo == "host.get" and p["monitored_hosts"] is True
        return [
            {"hostid": "2", "host": "srv-b", "name": "(Cia) sql01",
             "interfaces": [{"ip": "10.0.0.2", "dns": "", "useip": "1", "main": "0"},
                            {"ip": "10.0.0.9", "dns": "", "useip": "1", "main": "1"}],
             "parentTemplates": [{"name": "Windows by Zabbix agent"}, {"name": "ICMP Ping"}]},
            {"hostid": "1", "host": "srv-a", "name": "(Cia) App01",
             "interfaces": [{"ip": "", "dns": "app01.local", "useip": "0", "main": "1"}],
             "parentTemplates": []},
            {"hostid": "3", "host": "srv-c", "name": "(Cia) Sem-interface",
             "interfaces": [], "parentTemplates": []},
        ]


def test_coleta_escolhe_interface_principal():
    df = coleta.buscar_hosts(ZabbixFalso(), "A")
    enderecos = dict(zip(df["Nome técnico"], df["Endereço"]))
    assert enderecos == {"srv-b": "10.0.0.9", "srv-a": "app01.local", "srv-c": ""}
    assert df.loc[df["Nome técnico"] == "srv-b", "Templates"].iloc[0] == "ICMP Ping, Windows by Zabbix agent"


def test_tratamento_limpa_prefixo_e_ordena():
    df = tratamento.preparar(coleta.buscar_hosts(ZabbixFalso(), "A"), "Cia")
    assert list(df.columns) == ["Cliente", "Host", "Endereço", "Templates"]
    assert list(df["Host"]) == ["App01", "Sem-interface", "sql01"]   # sem '(Cia)', ordem alfabética
    assert set(df["Cliente"]) == {"Cia"}
