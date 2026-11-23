"""ETAPA 2 - TRATAMENTO: escolhe, renomeia e organiza as colunas do relatório."""
from __future__ import annotations

import pandas as pd

from relatorios.datas import FUSO

# campo da API -> nome na planilha  (a ordem aqui é a ordem das colunas)
COLUNAS = {
    "host_name": "Host",
    "ip_address_list": "IP",
    "ad_domain": "Domínio AD",
    "folder_path": "Pasta",
    "os_name": "Sistema operacional",
    "os_version": "Versão do SO",
    "product_build_number": "Versão do agente",
    "connection_status": "Conexão",
    "isolation_status": "Isolamento",
    "last_registration_time": "Último registro",
    "last_scheduled_scanUTC": "Último scan agendado",
    "last_manual_scanUTC": "Último scan manual",
}
DATAS_UTC = ["last_scheduled_scanUTC", "last_manual_scanUTC"]      # vêm em UTC: converte p/ Brasília
DATAS_SEM_CONVERSAO = ["last_registration_time"]                   # fuso não documentado: não converte


def preparar(df: pd.DataFrame, nome_cliente: str) -> pd.DataFrame:
    """Devolve o relatório: Cliente + colunas escolhidas, ordenado por nome do host."""
    out = pd.DataFrame(index=df.index)
    out["Cliente"] = nome_cliente
    for campo, rotulo in COLUNAS.items():
        serie = df[campo] if campo in df.columns else pd.Series("", index=df.index)
        if campo in DATAS_UTC:
            serie = _como_data(serie, utc=True)
        elif campo in DATAS_SEM_CONVERSAO:
            serie = _como_data(serie, utc=False)
        out[rotulo] = serie
    out = out.sort_values("Host", key=lambda s: s.astype(str).str.casefold())
    return out.reset_index(drop=True)


def _como_data(serie: pd.Series, utc: bool) -> pd.Series:
    """Converte para data quando possível; o que não der para converter fica como veio."""
    original = serie.astype(object).where(serie.notna(), "")
    convertido = pd.to_datetime(original.replace("", pd.NA), errors="coerce", utc=utc)
    if utc:
        convertido = convertido.dt.tz_convert(FUSO).dt.tz_localize(None)
    return convertido.astype(object).where(convertido.notna(), original)


def contagem_por_conexao(df: pd.DataFrame) -> dict[str, int]:
    """{status de conexão: quantidade}, para conferir com a tela do console."""
    return df["Conexão"].astype(str).value_counts().to_dict()
