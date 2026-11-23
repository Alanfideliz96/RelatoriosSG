import base64
import hashlib

import jwt
import pandas as pd
import pytest
import requests

from relatorios import config
from relatorios.trendmicro import coleta, tratamento
from relatorios.trendmicro.apex import ApexCentralClient, ErroApexCentral

AGENTES = {
    "result_code": 1, "result_description": "ok",
    "result_content": [
        {"entity_id": "2", "host_name": "srv-b", "ip_address_list": "10.0.0.2", "ad_domain": "X", "folder_path": "A\\B",
         "os_name": "Windows Server", "os_version": "10.0", "product_build_number": "14.0.1",
         "connection_status": "Online", "isolation_status": "Normal", "last_registration_time": "2026-11-01 10:00:00",
         "last_scheduled_scanUTC": "2026-11-02T03:30:00Z", "last_manual_scanUTC": "", "capabilities": ["a", "b"]},
        {"entity_id": "1", "host_name": "App01", "ip_address_list": "10.0.0.1", "connection_status": "Offline",
         "last_scheduled_scanUTC": "sem formato de data", "capabilities": []},
    ],
}


class ApexFalso:
    def chamar(self, metodo, caminho, parametros=None):
        assert (metodo, caminho) == ("GET", coleta.CAMINHO_AGENTES)
        return AGENTES


def test_coleta_e_tratamento():
    bruto = coleta.buscar_agentes(ApexFalso())
    assert len(bruto) == 2 and bruto.loc[0, "capabilities"] == "a;b"
    df = tratamento.preparar(bruto, "Cliente X")
    assert list(df["Host"]) == ["App01", "srv-b"]                       # ordem alfabética sem diferenciar maiúsculas
    srv = df[df["Host"] == "srv-b"].iloc[0]
    assert srv["Último scan agendado"] == pd.Timestamp("2026-11-02 00:30:00")   # 03:30 UTC = 00:30 Brasília
    assert srv["Último scan manual"] == ""                              # vazio continua vazio
    assert df.loc[0, "Último scan agendado"] == "sem formato de data"   # o que não é data fica como veio
    assert tratamento.contagem_por_conexao(df) == {"Offline": 1, "Online": 1}


def test_campos_ausentes_nao_quebram():
    df = tratamento.preparar(pd.DataFrame([{"host_name": "x"}]), "C")
    assert df.loc[0, "Host"] == "x" and df.loc[0, "IP"] == ""


def test_token_e_checksum_conforme_a_documentacao(monkeypatch):
    visto = {}

    class Resp:
        status_code = 200
        text = ""
        def json(self): return {"ok": True}

    def falso(metodo, url, headers=None, timeout=None):
        visto.update(metodo=metodo, url=url, headers=headers)
        return Resp()

    monkeypatch.setattr(requests, "request", falso)
    chave = "uma-chave-longa-de-teste-com-mais-de-32-bytes!!"
    cli = ApexCentralClient("https://x.test/", "APP-1", chave)
    cli.chamar("GET", "/WebApp/API/AgentResource/ProductAgents", {"HostName": "TestAgent"})

    assert visto["url"] == "https://x.test/WebApp/API/AgentResource/ProductAgents?HostName=TestAgent"
    carga = jwt.decode(visto["headers"]["Authorization"].split()[1], chave, algorithms=["HS256"])
    esperado = base64.b64encode(
        hashlib.sha256(b"GET|/webapp/api/agentresource/productagents?hostname=testagent||").digest()).decode()
    assert carga["appid"] == "APP-1" and carga["version"] == "V1" and carga["checksum"] == esperado


def test_erros_nao_vazam_segredos(monkeypatch):
    def cai(*a, **k):
        raise requests.ConnectionError("falha em https://x.test?token=SEGREDO")

    monkeypatch.setattr(requests, "request", cai)
    with pytest.raises(ErroApexCentral) as e:
        ApexCentralClient("https://x.test", "A", "chave-de-teste-bem-longa-0123456789ab").chamar("GET", "/x")
    assert "SEGREDO" not in str(e.value) and "ConnectionError" in str(e.value)


def test_credenciais_por_cliente(monkeypatch):
    monkeypatch.setenv("TRENDMICRO_cliente_URL", "cliente.exemplo.test")
    monkeypatch.setenv("TRENDMICRO_cliente_APP_ID", "a")
    monkeypatch.setenv("TRENDMICRO_cliente_API_KEY", "k")
    cfg = config.carregar_trendmicro("cliente")
    assert cfg.url == "https://cliente.exemplo.test"                     # https acrescentado
    with pytest.raises(RuntimeError, match="TRENDMICRO_OUTRO_URL"):
        config.carregar_trendmicro("outro")
