"""Orquestra o relatório de Elementos de TI: coleta -> tratamento -> saída."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from relatorios import config
from relatorios.elementos import coleta, tratamento
from relatorios.xlsx_util import salvar_tabela
from relatorios.zabbix_client import ZabbixClient

LARGURAS = {"Cliente": 22, "Host": 38, "Endereço": 22, "Templates": 70}


@dataclass
class Resumo:
    cliente: str
    total: int = 0
    arquivo: str = ""


def gerar_para_cliente(zabbix, cliente: config.Cliente, mes: str) -> Resumo:
    pasta = config.pasta_saida() / cliente.nome / mes

    bruto = coleta.buscar_hosts(zabbix, cliente.host_group)
    pasta.mkdir(parents=True, exist_ok=True)
    bruto.to_csv(pasta / f"elementos_bruto_{mes}.csv", index=False, encoding="utf-8-sig")

    df = tratamento.preparar(bruto, cliente.nome)

    destino = pasta / f"elementos_{cliente.nome}_{mes}.xlsx"
    salvar_tabela(
        df,
        destino,
        nome_aba="Elementos de TI",
        larguras=LARGURAS,
        info={
            "Cliente": cliente.nome,
            "Mês de referência": mes,
            "Coletado em": datetime.now().strftime("%d/%m/%Y %H:%M"),
            "Total de elementos": str(len(df)),
        },
    )
    return Resumo(cliente=cliente.nome, total=len(df), arquivo=str(destino))


def executar(mes: str, so_cliente: str | None = None) -> list[Resumo]:
    cfg = config.carregar_zabbix()
    zabbix = ZabbixClient(cfg.url, cfg.token, cfg.verificar_ssl, cfg.timeout)

    clientes = config.carregar_clientes()
    if so_cliente:
        clientes = [c for c in clientes if c.nome.casefold() == so_cliente.casefold()]
        if not clientes:
            raise ValueError(f"Cliente '{so_cliente}' não está em config/clientes.yaml")

    return [gerar_para_cliente(zabbix, c, mes) for c in clientes]
