"""Funções de padronização de nomes, compartilhadas entre relatórios."""
import re


def limpar_nome_host(host: str) -> str:
    """Tira o prefixo '(Nome do Cliente) ' do nome do host.

    '(Cliente) hostname'         -> 'hostname'
    '(Cliente) H1, (Cliente) H2' -> 'H1, H2'   (host com mais de um nome)

    Remove qualquer grupo entre parênteses no INÍCIO do nome (ou logo após
    uma vírgula), então funciona para todos os clientes sem configurar nada.
    """
    return re.sub(r"(^|,\s*)\([^)]*\)\s*", r"\1", host).strip()
