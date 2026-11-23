"""Leitura das configurações.

- Segredos (URL e token do Zabbix) vêm do arquivo .env  -> nunca vão pro Git.
- Regras de negócio (clientes, exclusões) vêm de arquivos YAML em config/
  -> você edita sem mexer no código.
"""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

import yaml
from dotenv import load_dotenv

# Raiz do projeto = duas pastas acima de src/relatorios/config.py
RAIZ = Path(__file__).resolve().parents[2]
PASTA_CONFIG = RAIZ / "config"

load_dotenv(RAIZ / ".env")  # carrega as variáveis do .env, se existir


@dataclass(frozen=True)
class ZabbixConfig:
    url: str
    token: str
    verificar_ssl: bool = True
    timeout: int = 60


@dataclass(frozen=True)
class Cliente:
    nome: str
    host_group: str
    # Nomes (exatos) dos SLAs do Zabbix usados no relatório do DPN.
    # Vazio = o cliente não participa do relatório do DPN.
    slas: tuple[str, ...] = ()
    # Prefixo das credenciais do Trend Micro no .env (ex.: "cliente" -> TRENDMICRO_cliente_URL ...).
    # Vazio = o cliente não participa do relatório do Trend Micro.
    trendmicro_credencial: str = ""
    # Tipos de detecção desejados (usado quando a coleta de logs existir).
    deteccoes: tuple[str, ...] = ()


def carregar_zabbix() -> ZabbixConfig:
    url, token = os.getenv("ZABBIX_URL"), os.getenv("ZABBIX_TOKEN")
    if not url or not token:
        raise RuntimeError("Defina ZABBIX_URL e ZABBIX_TOKEN no arquivo .env (veja .env.example).")
    verificar = os.getenv("ZABBIX_VERIFICAR_SSL", "true").lower() != "false"
    return ZabbixConfig(url=url, token=token, verificar_ssl=verificar)


@dataclass(frozen=True)
class TrendMicroConfig:
    url: str
    app_id: str
    api_key: str


def carregar_trendmicro(credencial: str) -> TrendMicroConfig:
    """Lê do .env as credenciais de UM cliente: TRENDMICRO_<CREDENCIAL>_URL / _APP_ID / _API_KEY."""
    prefixo = f"TRENDMICRO_{credencial.strip().upper()}_"
    url, app_id, chave = (os.getenv(prefixo + n, "").strip() for n in ("URL", "APP_ID", "API_KEY"))
    faltando = [prefixo + n for n, v in (("URL", url), ("APP_ID", app_id), ("API_KEY", chave)) if not v]
    if faltando:
        raise RuntimeError("Faltam no .env: " + ", ".join(faltando))
    if not url.lower().startswith(("http://", "https://")):
        url = "https://" + url      # o console às vezes mostra o endereço sem o https://
    return TrendMicroConfig(url=url.rstrip("/"), app_id=app_id, api_key=chave)


def carregar_clientes() -> list[Cliente]:
    dados = _ler_yaml(PASTA_CONFIG / "clientes.yaml")
    clientes = []
    for c in dados["clientes"]:
        tm = c.get("trendmicro") or {}
        clientes.append(
            Cliente(
                nome=c["nome"],
                host_group=c["host_group"],
                slas=tuple(c.get("slas", [])),
                trendmicro_credencial=str(tm.get("credencial", "")).strip().upper(),
                deteccoes=tuple(tm.get("deteccoes", [])),
            )
        )
    return clientes


def carregar_exclusoes() -> dict:
    dados = _ler_yaml(PASTA_CONFIG / "exclusoes.yaml")
    dados.setdefault("duracao_minima_minutos", 5)
    dados.setdefault("regras", [])
    # Uma regra sem filtro nenhum apagaria TODOS os incidentes -> barramos aqui.
    for regra in dados["regras"]:
        if not any(k in regra for k in ("cliente", "host", "problem_contem")):
            raise ValueError(f"Regra de exclusão sem filtro: {regra}")
    return dados


def pasta_saida() -> Path:
    return Path(os.getenv("PASTA_SAIDA", "./saida")).expanduser()


def _ler_yaml(caminho: Path) -> dict:
    with open(caminho, encoding="utf-8") as arquivo:
        return yaml.safe_load(arquivo) or {}
