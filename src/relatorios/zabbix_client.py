"""Cliente mínimo da API JSON-RPC do Zabbix.

É compartilhado por TODOS os relatórios: quando você criar o segundo
relatório, ele reaproveita este arquivo sem copiar nada.

Autenticação: token de API enviado no cabeçalho "Authorization: Bearer".
(Zabbix 6.4+). Em versões anteriores o token vai dentro do corpo da
requisição, no campo "auth" -- se for o seu caso, ajuste em `chamar()`.
"""
from __future__ import annotations

import requests


class ErroZabbix(Exception):
    """Erro devolvido pela API do Zabbix."""


class ZabbixClient:
    def __init__(self, url: str, token: str, verificar_ssl: bool = True, timeout: int = 60):
        self.endpoint = url.rstrip("/") + "/api_jsonrpc.php"
        self.timeout = timeout
        self.sessao = requests.Session()
        self.sessao.verify = verificar_ssl
        self.sessao.headers.update(
            {"Content-Type": "application/json-rpc", "Authorization": f"Bearer {token}"}
        )
        self._contador = 0  # id das requisições JSON-RPC

    def chamar(self, metodo: str, autenticar: bool = True, **parametros):
        """Chama um método da API (ex.: 'event.get') e devolve o campo 'result'.

        autenticar=False é só para métodos públicos, como 'apiinfo.version',
        que o Zabbix recusa se receberem o cabeçalho Authorization.
        """
        self._contador += 1
        corpo = {"jsonrpc": "2.0", "method": metodo, "params": parametros, "id": self._contador}
        # Valor None remove o cabeçalho da sessão só nesta requisição
        cabecalhos = {} if autenticar else {"Authorization": None}
        resposta = self.sessao.post(
            self.endpoint, json=corpo, headers=cabecalhos, timeout=self.timeout
        )
        resposta.raise_for_status()
        dados = resposta.json()
        if "error" in dados:
            erro = dados["error"]
            raise ErroZabbix(f"{metodo}: {erro.get('message')} - {erro.get('data')}")
        return dados["result"]
