"""Testes das regras de negócio. Rode com:  pytest"""
import pandas as pd

from relatorios.datas import intervalo_do_mes, mes_anterior
from relatorios.incidentes import tratamento
from relatorios.incidentes.coleta import COLUNAS, buscar_incidentes


def _df():
    return pd.DataFrame(
        {
            "Cliente": ["A"] * 4,
            "Host": ["SRV1", "SRV2", "SRV3", "SRV1"],
            "Problem": ["Disk low", "Teste de alerta X", "ICMP down", "Disk low"],
            "duracao_seg": [30, 600, 299, 300],
        }
    )


def test_formatar_duracao():
    assert tratamento.formatar_duracao(29) == "29s"
    assert tratamento.formatar_duracao(600) == "10m"
    assert tratamento.formatar_duracao(3900) == "1h 5m"


def test_remover_curtos_mantem_exatamente_5_minutos():
    df, removidos = tratamento.remover_curtos(_df(), 5)
    assert removidos == 2                      # 30s e 299s saem
    assert sorted(df["duracao_seg"]) == [300, 600]


def test_regra_por_problem_e_por_host():
    regras = [{"motivo": "teste", "problem_contem": "teste de alerta"},
              {"motivo": "srv3", "host": "srv3"}]
    df, removidos = tratamento.aplicar_exclusoes(_df(), regras)
    assert removidos == {"teste": 1, "srv3": 1}
    assert len(df) == 2


def test_meses():
    assert mes_anterior(pd.Timestamp("2026-01-15").date()) == "2025-12"
    inicio, fim = intervalo_do_mes("2026-12")
    assert fim - inicio == 31 * 86400 - 1


class ZabbixFalso:
    """Finge ser o Zabbix para testarmos sem rede."""
    def chamar(self, metodo, **p):
        if metodo == "hostgroup.get":
            return [{"groupid": "7", "name": "A"}]
        if "eventids" in p:
            return [{"eventid": "11", "clock": "1788000600"}]
        return [
            {"eventid": "1", "clock": "1788000000", "name": "Disk low", "severity": "2",
             "r_eventid": "11", "hosts": [{"name": "SRV1"}]},
            {"eventid": "2", "clock": "1788000000", "name": "Info", "severity": "1",
             "r_eventid": "0", "hosts": [{"name": "SRV2"}]},      # severidade fora do filtro
            {"eventid": "3", "clock": "1788000000", "name": "Aberto", "severity": "4",
             "r_eventid": "0", "hosts": [{"name": "SRV3"}]},      # ainda sem recuperação
        ]


def test_coleta_com_zabbix_falso():
    df = buscar_incidentes(ZabbixFalso(), "A", "2026-09")
    assert list(df.columns) == COLUNAS + ["duracao_seg"]
    assert len(df) == 2                                           # "Info" foi descartado
    resolvido = df[df["Host"] == "SRV1"].iloc[0]
    assert resolvido["Status"] == "RESOLVED" and resolvido["duracao_seg"] == 600
    assert df[df["Host"] == "SRV3"].iloc[0]["Status"] == "PROBLEM"


def test_limpar_nome_host():
    assert tratamento.limpar_nome_host("(cliente) XENAPPAPPS2") == "XENAPPAPPS2"
    assert tratamento.limpar_nome_host("(A) H1, (A) H2") == "H1, H2"
    assert tratamento.limpar_nome_host("SRV-SEM-PREFIXO") == "SRV-SEM-PREFIXO"


def test_separar_mostra_o_que_foi_removido_e_o_motivo():
    mantidos, curtos = tratamento.separar_curtos(_df(), 5)
    assert len(curtos) == 2 and set(curtos["Motivo"]) == {"Duração menor que 5 min"}
    assert sorted(curtos["duracao_seg"]) == [30, 299]

    regras = [{"motivo": "teste", "problem_contem": "teste de alerta"}, {"motivo": "nada", "host": "inexistente"}]
    resto, removidos, contagem = tratamento.separar_por_regras(mantidos, regras)
    assert contagem == {"teste": 1, "nada": 0}               # regra sem ocorrência aparece com 0
    assert list(removidos["Motivo"]) == ["teste"] and len(resto) == 1

    _, vazio, _ = tratamento.separar_por_regras(mantidos, [])
    assert len(vazio) == 0 and "Motivo" in vazio.columns
