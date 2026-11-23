from relatorios import config
from relatorios.zabbix_client import ZabbixClient

cfg = config.carregar_zabbix()
zbx = ZabbixClient(cfg.url, cfg.token, cfg.verificar_ssl)

print("== SLAs ==")
for s in zbx.chamar("sla.get", output="extend"):
    print(s["slaid"], s["name"], "| meta:", s["slo"], "| período:", s["period"])

print("\n== Serviços ==")
for sv in zbx.chamar("service.get", output=["serviceid", "name"]):
    print(sv["serviceid"], sv["name"])