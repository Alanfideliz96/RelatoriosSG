from types import SimpleNamespace

from relatorios import config, todos


def _clientes():
    return [
        config.Cliente("A", "A", slas=("SLA A",)),
        config.Cliente("B", "B"),                      # sem SLA: fora do DPN
    ]


def test_um_cliente_com_erro_nao_derruba_os_outros(monkeypatch, tmp_path, capsys):
    monkeypatch.setenv("PASTA_SAIDA", str(tmp_path))
    chamados = []

    def inc(zbx, cliente, mes, exclusoes):
        chamados.append(("incidentes", cliente.nome))
        if cliente.nome == "A":
            raise ValueError("Host Group não encontrado")
        return SimpleNamespace(coletados=10, removidos_curtos=3, removidos_regras={"r": 2}, finais=5)

    def ele(zbx, cliente, mes):
        chamados.append(("elementos", cliente.nome))
        return SimpleNamespace(total=7)

    def dp(zbx, cliente, mes):
        chamados.append(("dpn", cliente.nome))
        return SimpleNamespace(servicos=4, abaixo_da_meta=1)

    monkeypatch.setattr(todos.incidentes, "gerar_para_cliente", inc)
    monkeypatch.setattr(todos.elementos, "gerar_para_cliente", ele)
    monkeypatch.setattr(todos.dpn, "gerar_para_cliente", dp)

    codigo = todos.executar("2026-09", zabbix=object(), clientes=_clientes(), exclusoes={})

    assert codigo == 1                                              # houve erro -> código 1
    assert ("incidentes", "B") in chamados                          # B rodou mesmo com A falhando
    assert ("elementos", "A") in chamados and ("elementos", "B") in chamados
    assert [c for c in chamados if c[0] == "dpn"] == [("dpn", "A")]  # DPN só para quem tem SLA
    log = next((tmp_path / "logs").glob("todos_2026-09_*.log")).read_text(encoding="utf-8")
    assert "ERRO  incidentes" in log and "Host Group não encontrado" in log
    assert "5 no relatório" in log and "Traceback" in log           # detalhes completos ficam no arquivo
    assert "Traceback" not in capsys.readouterr().err               # terminal só mostra o resumo


def test_tudo_certo_devolve_zero(monkeypatch, tmp_path):
    monkeypatch.setenv("PASTA_SAIDA", str(tmp_path))
    monkeypatch.setattr(todos.elementos, "gerar_para_cliente", lambda z, c, m: SimpleNamespace(total=1))
    assert todos.executar("2026-09", ["elementos"], zabbix=object(), clientes=_clientes()) == 0
