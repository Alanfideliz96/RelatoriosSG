"""Cliente da API de automação do Apex Central (Trend Micro).

Autenticação (conforme a documentação da Trend): cada requisição leva um JWT (HS256)
assinado com a API key, contendo o App ID, a hora e um checksum da própria requisição:
    checksum = base64( SHA256( METODO | caminho+query em minúsculas | cabeçalhos | corpo ) )
A API key nunca é enviada; só a assinatura.
"""
from __future__ import annotations

import base64
import hashlib
import time
from urllib.parse import urlencode

import jwt  # PyJWT
import requests


class ErroApexCentral(Exception):
    """Erro devolvido pela API do Apex Central."""


class ApexCentralClient:
    def __init__(self, url: str, app_id: str, api_key: str, timeout: int = 120):
        self.url = url.rstrip("/")
        self.app_id = app_id
        self._api_key = api_key          # privado: nunca é impresso nem logado
        self.timeout = timeout

    def chamar(self, metodo: str, caminho: str, parametros: dict | None = None) -> dict:
        """Chama a API (ex.: GET /WebApp/API/AgentResource/ProductAgents) e devolve o JSON."""
        consulta = urlencode(parametros or {})
        caminho_e_query = caminho + ("?" + consulta if consulta else "")   # sem "?" se não há query
        cabecalhos = {
            "Authorization": "Bearer " + self._criar_token(metodo, caminho_e_query),
            "Content-Type": "application/json;charset=utf-8",
        }
        try:
            resposta = requests.request(metodo, self.url + caminho_e_query, headers=cabecalhos, timeout=self.timeout)
        except requests.RequestException as erro:
            # Só o tipo do erro: a mensagem original pode trazer detalhes da conexão.
            raise ErroApexCentral(f"Falha de conexão ({type(erro).__name__}). Verifique URL, rede e proxy.") from None
        if resposta.status_code == 401:
            raise ErroApexCentral("401: credenciais ou tempo inválidos (confira App ID/API key e o relógio do PC).")
        if resposta.status_code != 200:
            raise ErroApexCentral(f"HTTP {resposta.status_code}: {resposta.text[:300]}")
        return resposta.json()

    def _criar_token(self, metodo: str, caminho_e_query: str, corpo: str = "") -> str:
        texto = metodo.upper() + "|" + caminho_e_query.lower() + "||" + corpo   # cabeçalhos "API*": nenhum
        checksum = base64.b64encode(hashlib.sha256(texto.encode("utf-8")).digest()).decode("utf-8")
        carga = {"appid": self.app_id, "iat": int(time.time()), "version": "V1", "checksum": checksum}
        token = jwt.encode(carga, self._api_key, algorithm="HS256")
        return token if isinstance(token, str) else token.decode("utf-8")
