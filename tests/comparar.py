import pandas as pd

# Ajuste os caminhos: o CSV que você exportou do Zabbix e o bruto do script
manual = pd.read_csv("../saida/cliente/2026-09/zbx_problems_export.csv")
script = pd.read_csv("../saida/cliente/2026-09/bruto_2026-09.csv")

# Export do Zabbix: relógio de 12h (AM/PM). Script: 24h.
manual["Time"] = pd.to_datetime(manual["Time"], format="%Y-%m-%d %I:%M:%S %p")
script["Time"] = pd.to_datetime(script["Time"])

def chave(df):
    return (df["Time"].dt.strftime("%Y-%m-%d %H:%M:%S") + " | "
            + df["Host"].astype(str).str.strip() + " | "
            + df["Problem"].astype(str).str.strip())

so_no_manual = sorted(set(chave(manual)) - set(chave(script)))
so_no_script = sorted(set(chave(script)) - set(chave(manual)))

print("Só no export do Zabbix:", len(so_no_manual))
for c in so_no_manual[:20]:
    print("  ", c)
print("Só no script:", len(so_no_script))
for c in so_no_script[:20]:
    print("  ", c)