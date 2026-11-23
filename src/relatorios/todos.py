"""Roda TODOS os relatórios, de TODOS os clientes, de uma vez.

Pensado para uso agendado: se um relatório/cliente falhar, os outros continuam,
tudo é gravado num arquivo de log e o programa termina com código 1 se houve
algum erro (o Agendador de Tarefas do Windows mostra isso como falha).
"""
from __future__ import annotations

import logging
from datetime import datetime

from relatorios import config
from relatorios.dpn import gerar as dpn
from relatorios.elementos import gerar as elementos
from relatorios.incidentes import gerar as incidentes
from relatorios.zabbix_client import ZabbixClient

RELATORIOS = ("incidentes", "elementos", "dpn")


def executar(mes: str, relatorios=RELATORIOS, zabbix=None, clientes=None, exclusoes=None) -> int:
    """Gera os relatórios pedidos e devolve 0 (tudo certo) ou 1 (houve erro).

    Os parâmetros zabbix/clientes/exclusoes existem para os testes; no uso
    normal ficam vazios e são lidos da configuração.
    """
    log = _configurar_log(mes)
    if zabbix is None:
        cfg = config.carregar_zabbix()
        zabbix = ZabbixClient(cfg.url, cfg.token, cfg.verificar_ssl, cfg.timeout)
    clientes = clientes if clientes is not None else config.carregar_clientes()
    if exclusoes is None and "incidentes" in relatorios:
        exclusoes = config.carregar_exclusoes()

    log.info("Início: relatórios %s | mês %s | %d cliente(s)", ", ".join(relatorios), mes, len(clientes))
    erros = []
    for nome in relatorios:
        alvo = [c for c in clientes if c.slas] if nome == "dpn" else clientes  # DPN só p/ quem tem SLA
        for cliente in alvo:
            try:
                resumo = _rodar(nome, zabbix, cliente, mes, exclusoes)
                log.info("OK    %-10s %-25s %s", nome, cliente.nome, resumo)
            except Exception as erro:  # um cliente com problema não pode derrubar os demais
                erros.append((nome, cliente.nome, erro))
                log.error("ERRO  %-10s %-25s %s: %s", nome, cliente.nome, type(erro).__name__, erro)
                log.debug("Detalhes do erro", exc_info=True)  # traceback só no arquivo de log

    log.info("Fim: %d erro(s)", len(erros))
    for nome, cliente, erro in erros:
        log.info("  - %s / %s: %s", nome, cliente, erro)
    return 1 if erros else 0


def _rodar(nome: str, zabbix, cliente: config.Cliente, mes: str, exclusoes) -> str:
    """Executa um relatório para um cliente e devolve uma linha-resumo."""
    if nome == "incidentes":
        r = incidentes.gerar_para_cliente(zabbix, cliente, mes, exclusoes)
        por_regra = sum(r.removidos_regras.values())
        return (f"{r.coletados} coletados, {r.removidos_curtos} curtos, "
                f"{por_regra} por regra, {r.finais} no relatório")
    if nome == "elementos":
        r = elementos.gerar_para_cliente(zabbix, cliente, mes)
        return f"{r.total} elementos"
    if nome == "dpn":
        r = dpn.gerar_para_cliente(zabbix, cliente, mes)
        return f"{r.servicos} serviços, {r.abaixo_da_meta} abaixo da meta"
    raise ValueError(f"Relatório desconhecido: {nome}")


def _configurar_log(mes: str) -> logging.Logger:
    """Log no terminal (resumido) e em saida/logs/ (completo, com detalhes dos erros)."""
    pasta = config.pasta_saida() / "logs"
    pasta.mkdir(parents=True, exist_ok=True)
    arquivo = pasta / f"todos_{mes}_{datetime.now():%Y%m%d-%H%M%S}.log"

    log = logging.getLogger("relatorios.todos")
    log.setLevel(logging.DEBUG)
    log.handlers.clear()                      # evita linhas duplicadas se rodar 2x no mesmo processo
    log.propagate = False

    formato = logging.Formatter("%(asctime)s %(message)s", "%d/%m/%Y %H:%M:%S")
    console = logging.StreamHandler()
    console.setLevel(logging.INFO)
    console.setFormatter(formato)
    em_arquivo = logging.FileHandler(arquivo, encoding="utf-8")
    em_arquivo.setLevel(logging.DEBUG)
    em_arquivo.setFormatter(formato)
    log.addHandler(console)
    log.addHandler(em_arquivo)
    return log
