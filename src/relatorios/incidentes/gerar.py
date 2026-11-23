"""Orquestra o Relatório de Incidentes: coleta -> tratamento -> saída.

Este arquivo só "conduz a orquestra"; a lógica de verdade está nos módulos
coleta, tratamento e excel. Quando criar outro relatório, copie esta ideia.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import pandas as pd

from relatorios import config
from relatorios.incidentes import coleta, excel, tratamento
from relatorios.zabbix_client import ZabbixClient


@dataclass
class Resumo:
    """Números do processamento de um cliente (para você conferir)."""
    cliente: str
    coletados: int = 0
    removidos_curtos: int = 0
    removidos_regras: dict[str, int] = field(default_factory=dict)
    finais: int = 0
    arquivo: str = ""


def gerar_para_cliente(zabbix, cliente: config.Cliente, mes: str, exclusoes: dict) -> Resumo:
    resumo = Resumo(cliente=cliente.nome)

    # Pasta: <saida>/<Cliente>/<AAAA-MM>/
    pasta = config.pasta_saida() / cliente.nome / mes

    # 1) Coleta
    df = coleta.buscar_incidentes(zabbix, cliente.host_group, mes)
    resumo.coletados = len(df)
    excel.salvar_csv_bruto(df, pasta / f"bruto_{mes}.csv")

    # 2) Tratamento (a ordem importa: Cliente precisa existir antes das regras por cliente)
    df = tratamento.preencher_cliente_e_duracao(df, cliente.nome)
    df, curtos = tratamento.separar_curtos(df, exclusoes["duracao_minima_minutos"])
    df, por_regra, resumo.removidos_regras = tratamento.separar_por_regras(df, exclusoes["regras"])
    resumo.removidos_curtos = len(curtos)
    resumo.finais = len(df)
    removidos = pd.concat([curtos, por_regra])   # tudo que saiu, com o motivo de cada um

    # 3) Saída
    destino = pasta / f"incidentes_{cliente.nome}_{mes}.xlsx"
    excel.salvar_xlsx(df, destino, removidos=removidos)
    resumo.arquivo = str(destino)
    return resumo


def executar(mes: str, so_cliente: str | None = None) -> list[Resumo]:
    """Gera o relatório de todos os clientes (ou só de um) e devolve os resumos."""
    zbx_cfg = config.carregar_zabbix()
    zabbix = ZabbixClient(zbx_cfg.url, zbx_cfg.token, zbx_cfg.verificar_ssl, zbx_cfg.timeout)
    exclusoes = config.carregar_exclusoes()

    clientes = config.carregar_clientes()
    if so_cliente:
        clientes = [c for c in clientes if c.nome.casefold() == so_cliente.casefold()]
        if not clientes:
            raise ValueError(f"Cliente '{so_cliente}' não está em config/clientes.yaml")

    return [gerar_para_cliente(zabbix, c, mes, exclusoes) for c in clientes]
