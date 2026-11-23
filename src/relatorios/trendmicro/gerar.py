"""Orquestra o relatório do Trend Micro: coleta -> tratamento -> saída."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime

from relatorios import config
from relatorios.trendmicro import coleta, tratamento
from relatorios.trendmicro.apex import ApexCentralClient
from relatorios.xlsx_util import salvar_tabela

ABA = "Endpoints gerenciados"
LARGURAS = {
    "Cliente": 20, "Host": 28, "IP": 18, "Domínio AD": 22, "Pasta": 34, "Sistema operacional": 26,
    "Versão do SO": 14, "Versão do agente": 16, "Conexão": 14, "Isolamento": 14,
    "Último registro": 20, "Último scan agendado": 20, "Último scan manual": 20,
}
FORMATOS = {c: "dd/mm/yyyy hh:mm" for c in ("Último registro", "Último scan agendado", "Último scan manual")}


@dataclass
class Resumo:
    cliente: str
    total: int = 0
    por_conexao: dict[str, int] = field(default_factory=dict)
    arquivo: str = ""


def gerar_para_cliente(cliente: config.Cliente, mes: str, apex=None) -> Resumo:
    if apex is None:
        cfg = config.carregar_trendmicro(cliente.trendmicro_credencial)
        apex = ApexCentralClient(cfg.url, cfg.app_id, cfg.api_key)

    pasta = config.pasta_saida() / cliente.nome / mes
    bruto = coleta.buscar_agentes(apex)
    pasta.mkdir(parents=True, exist_ok=True)
    bruto.to_csv(pasta / f"trendmicro_endpoints_bruto_{mes}.csv", index=False, encoding="utf-8-sig")

    df = tratamento.preparar(bruto, cliente.nome)
    destino = pasta / f"trendmicro_{cliente.nome}_{mes}.xlsx"
    salvar_tabela(
        df, destino, nome_aba=ABA, larguras=LARGURAS, formatos=FORMATOS,
        info={
            "Cliente": cliente.nome,
            "Mês de referência": mes,
            "Coletado em": datetime.now().strftime("%d/%m/%Y %H:%M"),
            "Total de endpoints gerenciados": str(len(df)),
        },
    )
    return Resumo(cliente=cliente.nome, total=len(df), por_conexao=tratamento.contagem_por_conexao(df),
                  arquivo=str(destino))


def executar(mes: str, so_cliente: str | None = None) -> list[Resumo]:
    clientes = config.carregar_clientes()
    if so_cliente:
        clientes = [c for c in clientes if c.nome.casefold() == so_cliente.casefold()]
        if not clientes:
            raise ValueError(f"Cliente '{so_cliente}' não está em config/clientes.yaml")
        if not clientes[0].trendmicro_credencial:
            raise ValueError(f"Cliente '{so_cliente}' não tem 'trendmicro: credencial' em config/clientes.yaml")
    else:
        clientes = [c for c in clientes if c.trendmicro_credencial]
    return [gerar_para_cliente(c, mes) for c in clientes]
