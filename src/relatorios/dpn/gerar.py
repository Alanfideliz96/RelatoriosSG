"""Orquestra o relatório do DPN: coleta -> tratamento -> saída (tabela + gráfico)."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime

from relatorios import config
from relatorios.dpn import coleta, grafico, tratamento
from relatorios.xlsx_util import salvar_tabela
from relatorios.zabbix_client import ZabbixClient

ABA = "DPN"
LARGURAS = {
    "Cliente": 20, "SLA": 28, "Serviço": 44, "Período início": 19, "Período fim": 19,
    "Meta (%)": 10, "SLI (%)": 10, "Meta atingida": 14, "Disponibilidade": 16,
    "Indisponibilidade": 18, "Indisponibilidade (min)": 22,
    "Orçamento de erro restante": 26, "Paradas excluídas": 17,
}
FORMATOS = {
    "Período início": "dd/mm/yyyy hh:mm", "Período fim": "dd/mm/yyyy hh:mm",
    "Meta (%)": "0.000", "SLI (%)": "0.000", "Indisponibilidade (min)": "0.00",
}


@dataclass
class Resumo:
    cliente: str
    servicos: int = 0
    abaixo_da_meta: int = 0
    arquivo: str = ""
    piores: list[str] = field(default_factory=list)


def gerar_para_cliente(zabbix, cliente: config.Cliente, mes: str) -> Resumo:
    pasta = config.pasta_saida() / cliente.nome / mes

    bruto = coleta.buscar_sli(zabbix, cliente.slas, mes)
    pasta.mkdir(parents=True, exist_ok=True)
    bruto.to_csv(pasta / f"dpn_bruto_{mes}.csv", index=False, encoding="utf-8-sig")

    df = tratamento.preparar(bruto, cliente.nome)

    destino = pasta / f"dpn_{cliente.nome}_{mes}.xlsx"
    salvar_tabela(
        df, destino, nome_aba=ABA, larguras=LARGURAS, formatos=FORMATOS,
        info={
            "Cliente": cliente.nome,
            "SLAs": ", ".join(cliente.slas),
            "Mês de referência": mes,
            "Gerado em": datetime.now().strftime("%d/%m/%Y %H:%M"),
        },
        pos_processar=lambda wb: grafico.adicionar_grafico(wb, df, ABA),
    )

    abaixo = df[df["Meta atingida"] == "Não"]
    return Resumo(
        cliente=cliente.nome, servicos=len(df), abaixo_da_meta=len(abaixo),
        arquivo=str(destino), piores=list(abaixo["Serviço"].head(5)),
    )


def executar(mes: str, so_cliente: str | None = None) -> list[Resumo]:
    cfg = config.carregar_zabbix()
    zabbix = ZabbixClient(cfg.url, cfg.token, cfg.verificar_ssl, cfg.timeout)

    clientes = config.carregar_clientes()
    if so_cliente:
        clientes = [c for c in clientes if c.nome.casefold() == so_cliente.casefold()]
        if not clientes:
            raise ValueError(f"Cliente '{so_cliente}' não está em config/clientes.yaml")
        if not clientes[0].slas:
            raise ValueError(f"Cliente '{so_cliente}' não tem 'slas' em config/clientes.yaml")
    else:
        clientes = [c for c in clientes if c.slas]   # só quem participa do DPN

    return [gerar_para_cliente(zabbix, c, mes) for c in clientes]
