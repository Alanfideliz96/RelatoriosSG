"""Linha de comando.  Exemplos:

    relatorios incidentes                       # mês anterior, todos os clientes
    relatorios incidentes --mes 2026-09         # mês específico
    relatorios incidentes --cliente "cliente"
    relatorios elementos --cliente "cliente"
    relatorios dpn --mes 2026-09                # só clientes com 'slas' configurado
    relatorios trendmicro --cliente "cliente"    # só clientes com 'trendmicro: credencial'
    relatorios todos                            # os três relatórios, todos os clientes

Para adicionar um NOVO relatório no futuro: crie a pasta dele em
src/relatorios/ e registre um novo subcomando aqui.
"""
from __future__ import annotations

import argparse

from relatorios.datas import mes_anterior
from relatorios.dpn import gerar as gerar_dpn
from relatorios.elementos import gerar as gerar_elementos
from relatorios.incidentes import gerar as gerar_incidentes
from relatorios import todos as rodar_todos
from relatorios.trendmicro import gerar as gerar_trendmicro


def main() -> None:
    parser = argparse.ArgumentParser(prog="relatorios", description="Gerador de relatórios mensais")
    subcomandos = parser.add_subparsers(dest="relatorio", required=True)

    # Opções em comum a todos os relatórios
    for nome, ajuda in (
        ("incidentes", "Relatório de Incidentes (Zabbix)"),
        ("elementos", "Elementos de TI monitorados (Zabbix)"),
        ("dpn", "Relatório do DPN (SLA do Zabbix)"),
        ("trendmicro", "Endpoints gerenciados do Trend Micro (Apex Central)"),
    ):
        p = subcomandos.add_parser(nome, help=ajuda)
        p.add_argument("--mes", default=mes_anterior(), help="Mês AAAA-MM (padrão: mês anterior)")
        p.add_argument("--cliente", help="Gera só para este cliente (padrão: todos)")

    p_todos = subcomandos.add_parser("todos", help="Roda todos os relatórios de todos os clientes")
    p_todos.add_argument("--mes", default=mes_anterior(), help="Mês AAAA-MM (padrão: mês anterior)")
    p_todos.add_argument("--relatorios", default=",".join(rodar_todos.RELATORIOS),
                         help="Quais rodar, separados por vírgula (padrão: todos)")

    args = parser.parse_args()

    if args.relatorio == "todos":
        escolhidos = [r.strip() for r in args.relatorios.split(",") if r.strip()]
        invalidos = [r for r in escolhidos if r not in rodar_todos.RELATORIOS]
        if invalidos:
            parser.error(f"Relatório(s) desconhecido(s): {invalidos}. Opções: {list(rodar_todos.RELATORIOS)}")
        raise SystemExit(rodar_todos.executar(args.mes, escolhidos))   # 0 = ok, 1 = houve erro

    if args.relatorio == "incidentes":
        for r in gerar_incidentes.executar(args.mes, args.cliente):
            print(f"\n== {r.cliente} ({args.mes}) ==")
            print(f"  Coletados no Zabbix (Warning/High): {r.coletados}")
            print(f"  Removidos por duração curta:        {r.removidos_curtos}")
            for motivo, qtd in r.removidos_regras.items():
                print(f"  Removidos pela regra '{motivo}': {qtd}")
            print(f"  Incidentes no relatório:            {r.finais}")
            print(f"  Arquivo: {r.arquivo}")
            print("  (a aba 'Removidos' do arquivo lista o que foi descartado e o motivo)")

    elif args.relatorio == "elementos":
        for r in gerar_elementos.executar(args.mes, args.cliente):
            print(f"\n== {r.cliente} ({args.mes}) ==")
            print(f"  Elementos monitorados: {r.total}")
            print(f"  Arquivo: {r.arquivo}")

    elif args.relatorio == "trendmicro":
        for r in gerar_trendmicro.executar(args.mes, args.cliente):
            print(f"\n== {r.cliente} ({args.mes}) ==")
            print(f"  Endpoints gerenciados: {r.total}")
            for status, qtd in r.por_conexao.items():
                print(f"    - {status}: {qtd}")
            print(f"  Arquivo: {r.arquivo}")

    elif args.relatorio == "dpn":
        for r in gerar_dpn.executar(args.mes, args.cliente):
            print(f"\n== {r.cliente} ({args.mes}) ==")
            print(f"  Serviços no SLA: {r.servicos}")
            print(f"  Abaixo da meta:  {r.abaixo_da_meta}")
            for servico in r.piores:
                print(f"    - {servico}")
            print(f"  Arquivo: {r.arquivo}")


if __name__ == "__main__":
    main()
