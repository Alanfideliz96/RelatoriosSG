import pandas as pd
import pytest

from relatorios.dpn import coleta, tratamento


def _sla(period="2", tz="America/Sao_Paulo"):
    return {"slaid": "5", "name": "SLA Cia", "slo": "99.900", "period": period, "timezone": tz}


class ZabbixFalso:
    def __init__(self, sla=None):
        self.sla = sla or _sla()
        self.chamadas = []

    def chamar(self, metodo, **p):
        self.chamadas.append((metodo, p))
        if metodo == "sla.get":
            return [self.sla] if p["filter"]["name"] == ["SLA Cia"] else []
        if metodo == "sla.getsli":
            return {
                "periods": [{"period_from": p["period_from"], "period_to": p["period_from"] + 30 * 86400}],
                "serviceids": ["10", "11"],
                "sli": [[
                    {"uptime": 2_590_000, "downtime": 2_600, "sli": 99.9, "error_budget": 100, "excluded_downtimes": []},
                    {"uptime": 2_000_000, "downtime": 7_200, "sli": 99.2, "error_budget": -4_600,
                     "excluded_downtimes": [{"period_from": 1, "period_to": 2}]},
                ]],
            }
        if metodo == "service.get":
            return [{"serviceid": "10", "name": "(Cia) Link internet"}, {"serviceid": "11", "name": "ERP"}]
        raise AssertionError(metodo)


def test_coleta_junta_servico_e_resultado():
    zbx = ZabbixFalso()
    df = coleta.buscar_sli(zbx, ["SLA Cia"], "2026-09")
    assert list(df["Serviço"]) == ["(Cia) Link internet", "ERP"]
    assert list(df["sli"]) == [99.9, 99.2]
    assert list(df["paradas_excluidas"]) == [0, 1]
    # 01/09/2026 00:00 em Brasília = 03:00 UTC
    chamada = next(p for m, p in zbx.chamadas if m == "sla.getsli")
    assert chamada["period_from"] == 1788231600 and chamada["periods"] == 1


def test_sla_inexistente_e_nao_mensal():
    with pytest.raises(ValueError, match="não encontrado"):
        coleta.buscar_sli(ZabbixFalso(), ["Outro"], "2026-09")
    with pytest.raises(ValueError, match="não é mensal"):
        coleta.buscar_sli(ZabbixFalso(_sla(period="1")), ["SLA Cia"], "2026-09")


def test_fuso_invalido_cai_no_padrao():
    assert coleta._inicio_do_mes("2026-09", "System default") == coleta._inicio_do_mes("2026-09", None)


def test_formatar_hms():
    assert tratamento.formatar_hms(7_509) == "2h 05m 09s"
    assert tratamento.formatar_hms(-4_600) == "-1h 16m 40s"


def test_tratamento_meta_limpa_nome_e_ordena_pelo_pior():
    bruto = coleta.buscar_sli(ZabbixFalso(), ["SLA Cia"], "2026-09")
    df = tratamento.preparar(bruto, "Cia")
    assert list(df.columns) == tratamento.COLUNAS_FINAIS
    assert list(df["Serviço"]) == ["ERP", "Link internet"]          # pior SLI primeiro, sem '(Cia)'
    assert list(df["Meta atingida"]) == ["Não", "Sim"]               # 99.9 >= 99.9 conta como atingida
    assert df.loc[0, "Indisponibilidade (min)"] == 120.0
