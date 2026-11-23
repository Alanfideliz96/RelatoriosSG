from relatorios import config
from relatorios.zabbix_client import ZabbixClient

cfg = config.carregar_zabbix()
zbx = ZabbixClient(cfg.url, cfg.token, cfg.verificar_ssl)

print("Versão:", zbx.chamar("apiinfo.version", autenticar=False))
for g in zbx.chamar("hostgroup.get", output=["groupid", "name"]):
    print(g["groupid"], g["name"])