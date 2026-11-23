"""Teste de conexão com a API de automação do Apex Central (Standard Endpoint Protection).

Uso (na raiz do projeto, com o ambiente virtual ativo):
    pip install pyjwt
    python teste_trendmicro.py

Precisa destas variáveis no arquivo .env (os 3 valores aparecem na tela
"Automation API Access Settings" do console, ao adicionar a aplicação):
    TRENDMICRO_URL=https://...        (o "API URL" da tela, sem barra no final)
    TRENDMICRO_APP_ID=...
    TRENDMICRO_API_KEY=...

O script lista os agentes (endpoints gerenciados) e mostra só o ESQUELETO da resposta
(nomes dos campos e quantidade de itens), sem os valores. Assim você pode me enviar
o resultado sem expor nomes de máquinas, IPs ou dados do cliente.
Segredos (App ID e API key) nunca são impressos.
"""
import base64
import hashlib
import json
import os
import sys
import time

import jwt  # PyJWT
import requests
from dotenv import load_dotenv

load_dotenv()
URL = os.getenv("TRENDMICRO_URL", "").rstrip("/")
APP_ID = os.getenv("TRENDMICRO_APP_ID")
API_KEY = os.getenv("TRENDMICRO_API_KEY")
if not (URL and APP_ID and API_KEY):
    sys.exit("Defina TRENDMICRO_URL, TRENDMICRO_APP_ID e TRENDMICRO_API_KEY no arquivo .env")


def calcular_checksum(metodo: str, caminho_e_query: str, cabecalhos: str = "", corpo: str = "") -> str:
    """Checksum da requisição, no formato exigido pelo Apex Central:
    base64( SHA256( METODO | caminho+query em minúsculas | cabeçalhos | corpo ) )."""
    texto = metodo.upper() + "|" + caminho_e_query.lower() + "|" + cabecalhos + "|" + corpo
    return base64.b64encode(hashlib.sha256(texto.encode("utf-8")).digest()).decode("utf-8")


def criar_token(metodo: str, caminho_e_query: str, corpo: str = "") -> str:
    """JWT (HS256) assinado com a API key. 'iat' = hora atual; o Apex Central recusa
    (401) se a requisição chegar depois do tempo limite configurado na aplicação."""
    carga = {
        "appid": APP_ID,
        "iat": int(time.time()),
        "version": "V1",
        "checksum": calcular_checksum(metodo, caminho_e_query, "", corpo),
    }
    token = jwt.encode(carga, API_KEY, algorithm="HS256")
    return token if isinstance(token, str) else token.decode("utf-8")


def esqueleto(valor):
    """Troca os valores pelo nome do tipo, mantendo só a estrutura (1º item de cada lista)."""
    if isinstance(valor, dict):
        return {chave: esqueleto(v) for chave, v in valor.items()}
    if isinstance(valor, list):
        return [f"({len(valor)} itens)", esqueleto(valor[0])] if valor else ["(vazia)"]
    return type(valor).__name__


CAMINHO = "/WebApp/API/AgentResource/ProductAgents"   # lista os Security Agents (endpoints gerenciados)

try:
    resposta = requests.get(
        URL + CAMINHO,
        headers={
            "Authorization": "Bearer " + criar_token("GET", CAMINHO),
            "Content-Type": "application/json;charset=utf-8",
        },
        timeout=120,
    )
except requests.RequestException as erro:
    sys.exit(f"Falha de conexão ({type(erro).__name__}). Verifique a URL, a rede e o proxy.")

print("Status HTTP:", resposta.status_code)
if resposta.status_code == 401:
    sys.exit("401: credenciais ou tempo inválidos. Confira App ID/API key e se o relógio do PC está certo.")
if resposta.status_code != 200:
    sys.exit(resposta.text[:400])

print("Estrutura da resposta (sem valores):")
print(json.dumps(esqueleto(resposta.json()), indent=2, ensure_ascii=False))
