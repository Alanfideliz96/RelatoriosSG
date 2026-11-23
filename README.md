# relatorios

Automação dos relatórios mensais enviados aos clientes. Os dados vêm do Zabbix (e, no futuro, de outras fontes), são tratados com as mesmas regras que eram aplicadas à mão e saem em planilhas Excel prontas para colar nos templates.

> Documentação atualizada em novembro/2026. Quando algo mudar de status, atualize a tabela da seção 2.

---

## 1. Visão geral

- Linguagem: Python 3.10 ou superior, executado no Windows (ambiente virtual `.venv`).
- Um comando de linha (`relatorios`) com um subcomando por relatório.
- Cada cliente é cadastrado em `config/clientes.yaml`. As regras de negócio ficam em arquivos YAML, sem precisar mexer no código.
- Segredos (URLs, tokens, chaves) ficam só no `.env`, que nunca vai para o Git.
- Cada relatório segue as mesmas três etapas: **coleta** (busca os dados), **tratamento** (regras de negócio) e **saída** (arquivos em `saida/`).
- A colagem nos templates Excel (com tabelas dinâmicas, segmentações e gráficos) **continua manual**. Ver seção 8.

---

## 2. Status dos relatórios

| Relatório | Comando | Fonte | Status |
|---|---|---|---|
| Relatório de Incidentes | `relatorios incidentes` | Zabbix | **Funcionando.** Validado contra o relatório manual de 2 clientes. |
| Elementos de TI monitorados | `relatorios elementos` | Zabbix | **Funcionando.** Validado contra o relatório manual de 1 cliente. |
| DPN (SLA) | `relatorios dpn` | Zabbix (módulo SLA) | **Funcionando.** Validado contra o relatório manual de 1 cliente. Só SLAs com período mensal. |
| Execução em lote | `relatorios todos` | os três acima | **Pronto, sem execução real em todos os clientes ainda.** Testado só com dados simulados. Não inclui o Trend Micro. |
| Trend Micro | `relatorios trendmicro` | Apex Central (Vision One) | **Não funcionando ainda.** Ver seção 6.4. |
| Tickets (Movidesk) | nenhum | Movidesk | **Não implementado.** Sem acesso à API do Movidesk. |
| Colagem automática nos templates Excel | nenhum | Excel | **Não implementado.** Decisão de manter manual por enquanto. |

---

## 3. Estrutura do projeto

```
relatorios/
├── config/
│   ├── clientes.yaml          # clientes, Host Groups, SLAs e credencial do Trend Micro
│   └── exclusoes.yaml         # duração mínima e regras de exclusão dos incidentes
├── src/relatorios/
│   ├── cli.py                 # comando "relatorios" e seus subcomandos
│   ├── config.py              # lê .env e os YAMLs
│   ├── datas.py               # mês anterior, intervalo do mês, fuso de Brasília
│   ├── nomes.py               # limpa o prefixo "(Cliente)" dos nomes de host
│   ├── todos.py               # executa todos os relatórios, com log e código de saída
│   ├── xlsx_util.py           # grava planilhas (tabela, formatos, aba de informações)
│   ├── zabbix_client.py       # cliente da API do Zabbix
│   ├── zabbix_util.py         # consultas do Zabbix usadas por mais de um relatório
│   ├── incidentes/            # coleta, tratamento, excel, gerar
│   ├── elementos/             # coleta, tratamento, gerar
│   ├── dpn/                   # coleta, tratamento, grafico, gerar
│   └── trendmicro/            # apex, coleta, tratamento, gerar  (NÃO FUNCIONANDO AINDA)
├── tests/                     # testes automáticos (pytest)
├── comparar_final.py          # compara o relatório manual com o gerado
├── rodar_todos.bat            # usado pelo Agendador de Tarefas do Windows
├── teste_conexao.py           # teste manual de conexão com o Zabbix
├── teste_sla.py               # lista SLAs e serviços do Zabbix (para achar o nome exato)
├── teste_trendmicro.py        # teste manual de conexão com o Apex Central
├── .env.example               # modelo do arquivo de segredos
├── .gitignore
└── pyproject.toml
```

Observação: existe também um `teste_movidesk.py` que não é usado, porque não há acesso à API do Movidesk.

---

## 4. Instalação e configuração

### 4.1 Instalação

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -e ".[dev]"
```

O `-e` instala o projeto em modo editável (alterações no código valem na hora) e cria o comando `relatorios`. Rode novamente `pip install -e .` quando o `pyproject.toml` ganhar uma dependência nova.

### 4.2 Arquivo `.env`

Copie o `.env.example` para `.env` e preencha:

```dotenv
ZABBIX_URL=https://seu-zabbix
ZABBIX_TOKEN=token-da-api
ZABBIX_VERIFICAR_SSL=true          # "false" só para certificado interno/autoassinado
PASTA_SAIDA=C:\Relatorios\saida    # use um caminho absoluto se for agendar

# Trend Micro: um bloco por cliente, com um prefixo curto (sem espaços/acentos)
TRENDMICRO_cliente_URL=https://xxxx.manage.trendmicro.com
TRENDMICRO_cliente_APP_ID=...
TRENDMICRO_cliente_API_KEY=...
```

- O token do Zabbix é criado em *Users → API tokens*. Use um usuário somente leitura, restrito aos Host Groups dos clientes.
- O token no cabeçalho `Authorization: Bearer` exige Zabbix 6.4 ou superior (é o caso do ambiente atual).
- A URL do Zabbix é só o endereço base, sem `/api_jsonrpc.php`.

### 4.3 `config/clientes.yaml`

```yaml
clientes:
  - nome: Nome do Cliente              # vai na coluna Cliente e no nome das pastas
    host_group: "Nome exato do Host Group no Zabbix"
    slas:                              # opcional: só para clientes com DPN
      - "Nome exato do SLA no Zabbix"
    trendmicro:                        # opcional: só para clientes com Trend Micro
      credencial: cliente               # prefixo das variáveis TRENDMICRO_cliente_* do .env
```

Regras do YAML: o `-` aparece uma vez por cliente (antes de `nome`); `nome`, `host_group`, `slas` e `trendmicro` ficam na mesma coluna; use espaços, não Tab.

### 4.4 `config/exclusoes.yaml`

```yaml
duracao_minima_minutos: 5              # incidentes menores que isso são removidos
regras:
  - motivo: "Texto que aparece no resumo e na aba Removidos"
    problem_contem: "trecho do nome do problema"   # sem diferenciar maiúsculas
    host: "NOME-DO-HOST"                           # opcional, nome exato
    cliente: "Nome do Cliente"                     # opcional, aceita com ou sem parênteses
```

Cada regra precisa de pelo menos um filtro (senão apagaria tudo). Quando há mais de um filtro na mesma regra, todos precisam bater. As regras valem para **todos** os clientes, a menos que a regra tenha o filtro `cliente`.

---

## 5. Uso

```powershell
relatorios incidentes                           # mês anterior, todos os clientes
relatorios incidentes --mes 2026-09             # mês específico
relatorios incidentes --cliente "Nome do Cliente"

relatorios elementos --cliente "Nome do Cliente"
relatorios dpn --mes 2026-09                    # só clientes que têm "slas"

relatorios todos                                # incidentes + elementos + dpn, todos os clientes
relatorios todos --mes 2026-09 --relatorios incidentes,dpn
```

Se `--mes` não for informado, o padrão é o **mês anterior**. Todos os arquivos saem em:

```
saida\<Cliente>\<AAAA-MM>\
```

Rodar de novo o mesmo cliente e mês **sobrescreve** os arquivos daquela pasta. Se o `.xlsx` estiver aberto no Excel, o Windows impede a gravação (`PermissionError`): feche o arquivo e rode de novo.

---

## 6. Os relatórios

### 6.1 Relatório de Incidentes (funcionando)

Equivale a: Zabbix → Problems → History → Host Group → severidades Warning e High → exportar.

1. **Coleta** (API `event.get`): eventos de problema do mês, com o host, severidade Warning (2) e High (4) e o horário de recuperação.
2. **Tratamento**, nesta ordem:
   - Preenche a coluna **Cliente** no padrão do template, com parênteses: `(Nome do Cliente)`.
   - Remove o prefixo `(Cliente)` do nome do host.
   - Calcula a duração no formato do Zabbix (até três unidades: `2d 14h 27m`, `1h 7s`, `1M 3d 16h`; mês = 30 dias).
   - Remove incidentes com duração **menor** que 5 minutos (exatamente 5m00s é mantido).
   - Aplica as regras de `exclusoes.yaml`.
3. **Saída**:
   - `incidentes_<Cliente>_<mês>.xlsx`, aba **Incidentes** (colunas: Severity, Time, Recovery time, Status, Cliente, Host, Problem, Duration), que é a que se cola no template.
   - Aba **Removidos**, no mesmo arquivo: tudo que foi descartado, com a coluna **Motivo**. Serve para auditar e para criar regras.
   - `bruto_<mês>.csv`: tudo que veio do Zabbix, sem nenhum filtro.

Comportamentos a conhecer:

- Incidentes ainda abertos entram com Status `PROBLEM` e a duração contada **até o momento da execução**.
- Os horários são convertidos para o fuso de Brasília.
- O resumo no terminal mostra: coletados, removidos por duração curta, removidos por cada regra e total no relatório.

Colagem no template: a aba de dados é a `sheet0` (oculta). Cole as linhas e use *Dados → Atualizar Tudo*. As tabelas dinâmicas leem as colunas A a H inteiras, então não é preciso ajustar intervalos.

### 6.2 Elementos de TI monitorados (funcionando)

Lista os hosts **ativos** (monitorados) do Host Group do cliente (API `host.get`).

- Colunas: Cliente, Host (sem o prefixo `(Cliente)`), Endereço (IP ou DNS da interface principal) e Templates ligados.
- Saída: `elementos_<Cliente>_<mês>.xlsx` (abas **Elementos de TI** e **Informações**) e `elementos_bruto_<mês>.csv`.
- **O Zabbix não guarda histórico da lista de hosts.** O relatório é uma foto do momento em que o script roda, mesmo que se use `--mes` com um mês passado (o mês só nomeia a pasta e o arquivo). A aba Informações registra a data e a hora da coleta. O ideal é rodar nos primeiros dias do mês.
- Hosts **desabilitados** não aparecem. Se o relatório manual os incluía, a diferença é esperada.

### 6.3 DPN (funcionando)

Lê o resultado dos SLAs do Zabbix, o mesmo dado de *Services → SLA report* (APIs `sla.get`, `sla.getsli` e `service.get`).

- Cada cliente declara seus SLAs em `clientes.yaml` (`slas:`), pelo nome exato.
- **Só SLAs com período mensal** são aceitos. Os outros param com uma mensagem clara.
- O mês é calculado no fuso do próprio SLA, para os períodos coincidirem com o *SLA report*.
- Saída: `dpn_<Cliente>_<mês>.xlsx` com as abas **DPN** (uma linha por serviço), **Informações** e **Gráfico** (barras de SLI contra a meta), mais `dpn_bruto_<mês>.csv`.
- Colunas da aba DPN: Cliente, SLA, Serviço, Período início, Período fim, Meta (%), SLI (%), Meta atingida, Disponibilidade, Indisponibilidade, Indisponibilidade (min), Orçamento de erro restante e Paradas excluídas.
- "Meta atingida" significa SLI **maior ou igual** à meta. A tabela vem ordenada com os piores SLI primeiro.

### 6.4 Trend Micro (NÃO FUNCIONANDO AINDA)

> **Status: em desenvolvimento. Não usar em produção.** O comando existe no projeto, mas não foi validado contra o console de nenhum cliente e a parte principal (os logs de detecção) não foi implementada.

O que existe:

- Teste de conexão (`teste_trendmicro.py <PREFIXO>`): **funcionou** contra o console de um cliente (HTTP 200, lista de agentes retornada).
- Cliente da API de automação do Apex Central (`trendmicro/apex.py`): autenticação por token JWT assinado com a API key. Coberto por testes com resposta simulada.
- `relatorios trendmicro`: gera a planilha de **endpoints gerenciados** (host, IP, domínio AD, pasta, sistema, versão do agente, conexão, isolamento, último registro e últimos scans). Está coberto por testes com dados simulados, **mas ainda não foi executado e conferido contra o console real**. Formatos de data e valores do campo de conexão ainda não confirmados.
- As credenciais são **por cliente** (cada cliente tem o seu console): `TRENDMICRO_<PREFIXO>_URL`, `_APP_ID` e `_API_KEY` no `.env`, ligadas ao cliente pelo campo `trendmicro: credencial:` no `clientes.yaml`.

O que **não** existe:

| Item | Situação |
|---|---|
| Logs de detecção (Virus/Malware, Spyware/Grayware, Behavior Monitoring, Intrusion Prevention, Web Reputation) | **Não implementado.** A documentação oficial do Apex Central não lista uma API de logs; uma integração de terceiros sugere que ela exista, mas não foi confirmado. Caminho provável: ler arquivos exportados do *Log Query* (CSV/XML) e consolidar. Falta uma amostra anonimizada do arquivo exportado. |
| Tipos extras de detecção (Attack Discovery, Predictive Machine Learning, C&C Callbacks) | Não implementado. A lista de tipos por cliente está prevista em `trendmicro: deteccoes:`, mas o campo ainda não é usado. |
| Endpoints não gerenciados (Cyber Risk Overview → Security Configuration Overview) | Não implementado. Tela do Vision One, provavelmente com outra API e outra chave; não confirmado. |
| Deep Security | Fora do escopo por enquanto. |
| Inclusão no `relatorios todos` | Não incluído, de propósito. |

Pontos de atenção quando for retomado:

- A lista de endpoints é uma foto do momento da execução.
- Cada chave nova exige criar uma aplicação em *Administration → Settings → Automation API Access Settings* de **cada** console de cliente, com o menor tipo de API possível (somente leitura).

---

## 7. Comparar relatório manual × gerado

O `comparar_final.py` compara o seu relatório feito à mão com o gerado, mostra o que existe só de um lado e os campos que divergem, e salva `comparacao_<arquivo>.xlsx` ao lado do arquivo gerado.

```powershell
# Incidentes: o "manual" é a aba sheet0 do template (vários meses e clientes: filtre por mês e cliente)
python comparar_final.py --tipo incidentes `
  --manual "C:\...\Relatório de Incidentes.xlsx" `
  --gerado "saida\Cliente\2026-09\incidentes_Cliente_2026-09.xlsx" `
  --mes 2026-09 --cliente "Cliente"

# DPN: use --renomear quando os nomes das colunas do seu arquivo forem diferentes
python comparar_final.py --tipo dpn `
  --manual "C:\...\DPN.xlsx" --aba-manual "Planilha1" `
  --gerado "saida\Cliente\2026-09\dpn_Cliente_2026-09.xlsx" `
  --renomear "Equipamento=Serviço" --renomear "Disponibilidade=SLI (%)"

# Qualquer outra lista (ex.: elementos de TI)
python comparar_final.py --tipo livre --manual ... --gerado ... --aba-gerado "Elementos de TI" `
  --chave Host --comparar Host
```

Ele ignora o prefixo `(Cliente)` nos hosts, trata `(Cliente)` e `Cliente` como o mesmo cliente, compara datas ao segundo e números com tolerância, e aceita `99,9%` como `99.9`. Para incidentes, "só no manual" costuma ser o que você manteve e o script removeu, e "só no gerado" é o que você excluiu à mão e ainda não virou regra.

---

## 8. Template Excel: colagem manual

Os templates têm tabelas dinâmicas, segmentações e gráficos. Biblioteca `openpyxl` **apaga** esses elementos ao salvar, por isso o script **nunca grava dentro do template**: ele gera um arquivo só com os dados do mês, nas colunas certas, e você cola no template e atualiza tudo.

Automatizar isso é possível comandando o próprio Excel (por exemplo, com `xlwings`) numa máquina Windows com Excel instalado, mas exige informações sobre nomes e pastas dos templates e não foi feito.

---

## 9. Execução em lote e agendamento

`relatorios todos` roda incidentes, elementos e DPN para todos os clientes (o DPN só para quem tem `slas`).

- Se um relatório ou cliente falhar, **os outros continuam**.
- No terminal aparece uma linha por relatório e cliente (OK com os números, ou ERRO com o motivo).
- O log completo, com os detalhes dos erros, fica em `saida\logs\todos_<mês>_<data>.log`.
- O programa termina com **código 1** se houve algum erro, e 0 se tudo deu certo. O Agendador de Tarefas registra o código.

### Agendar no Windows (ainda não configurado)

1. Use um caminho absoluto em `PASTA_SAIDA` no `.env`.
2. Teste o `rodar_todos.bat` com duplo clique.
3. Crie a tarefa:

```powershell
schtasks /Create /TN "Relatorios mensais" /SC MONTHLY /D 1 /ST 07:00 /TR "C:\caminho\do\projeto\rodar_todos.bat"
```

4. No Agendador de Tarefas, marque *Executar a tarefa o mais rápido possível após uma inicialização agendada ser perdida*.

O computador precisa estar ligado e com acesso ao Zabbix (VPN, se for o caso). Por padrão a tarefa só roda com o usuário logado.

### Carga no Zabbix

O script usa só a API de leitura e roda **um cliente por vez, em sequência**. O risco realista é o banco ficar lento se já estiver no limite, não o servidor cair. Recomendações:

- Na primeira execução completa, comece por um cliente (o maior), cronometre, depois suba para alguns e só então rode todos.
- Evite horários de pico e de fim de expediente (por exemplo, não fazer a primeira rodada completa numa sexta à tarde).
- Mantenha o usuário da API somente leitura.
- Uma **pausa configurável entre clientes** e a **divisão da consulta de eventos por semana** estão previstas, mas **não foram implementadas**.

---

## 10. Segurança

- `.env` fora do Git (já está no `.gitignore`) e **fora de pastas sincronizadas** com OneDrive ou similares.
- Nunca cole o `.env`, tokens ou chaves em chats, e-mails ou chamados. As mensagens de erro e os scripts de teste não imprimem segredos; a saída deles pode ser compartilhada.
- Usuário do Zabbix só de leitura, com acesso restrito aos Host Groups dos clientes.
- Trend Micro: uma aplicação por cliente, só leitura, nome padronizado. Se uma chave vazar, gere uma nova na mesma tela (a anterior deixa de valer).
- Mantenha um inventário das chaves (cliente, data de criação, quem criou, quando renovar), **sem** as chaves dentro.
- Os arquivos em `saida\` contêm dados de clientes (nomes de máquinas, IPs, incidentes). Trate-os com o mesmo cuidado do relatório enviado.

---

## 11. Testes

```powershell
pytest
```

A suíte (23 testes na data deste documento) usa um Zabbix e um Apex Central **simulados**: não acessa nenhum sistema real. Ela cobre as regras de tratamento, os formatos de duração e de data, a montagem das planilhas, o isolamento de erros do `todos`, o token e o checksum do Apex Central e o fato de que erros não vazam segredos.

Os testes **não** substituem a conferência contra o relatório manual: foi essa conferência (com `comparar_final.py`) que validou os relatórios do Zabbix.

---

## 12. Limitações conhecidas

- Colagem nos templates é manual.
- Elementos de TI e Trend Micro mostram o estado do momento da execução.
- DPN aceita só SLAs mensais.
- `todos` não inclui o Trend Micro, e a primeira execução real em todos os clientes ainda não foi feita.
- Não há pausa entre clientes no `todos`.
- Incidentes abertos têm a duração contada até a hora em que o relatório é gerado.
- Os tickets do Movidesk não são automatizados (sem acesso à API).

## 13. Próximos passos

1. Primeira rodada de `relatorios todos`, em horário tranquilo, começando por poucos clientes.
2. Agendar a execução mensal.
3. **Trend Micro:** validar o relatório de endpoints gerenciados no console real; obter uma amostra anonimizada de uma exportação do *Log Query*; implementar a leitura dos logs de detecção; avaliar os endpoints não gerenciados.
4. Opcional: pausa entre clientes e consulta de eventos dividida por semana.
5. Opcional: colar automaticamente nos templates Excel.
6. Futuro: Deep Security.

---

## 14. Como adicionar um novo relatório

1. Crie a pasta `src/relatorios/<nome>/` com `coleta.py`, `tratamento.py` e `gerar.py`, seguindo os relatórios existentes.
2. Reaproveite `config.py`, `xlsx_util.py`, `datas.py`, `nomes.py` e o cliente da fonte de dados.
3. Registre o subcomando em `cli.py` e, se fizer sentido, inclua o relatório em `RELATORIOS` no `todos.py`.
4. Escreva testes com a fonte simulada em `tests/`.
5. Valide contra o relatório manual com o `comparar_final.py` **antes** de usar de verdade.
6. Atualize este documento, principalmente a tabela de status.

---

## 15. Solução de problemas

| Sintoma | Causa provável | O que fazer |
|---|---|---|
| `does not appear to be a Python project: neither 'setup.py' nor 'pyproject.toml'` | Comando rodado fora da pasta do projeto | Entre na pasta onde está o `pyproject.toml` |
| `apiinfo.version ... must be called without authorization header` | Esse método do Zabbix é público | Use `autenticar=False` (já previsto no `zabbix_client.py`) |
| `Host Group não encontrado no Zabbix` | Nome diferente do Zabbix | Copie o nome exato (`teste_conexao.py` lista os grupos) |
| `SLA não encontrado` / `não é mensal` | Nome errado, ou SLA com outro período | Use `teste_sla.py`; só SLAs mensais são aceitos |
| `Cliente 'X' não tem 'slas'` | Falta o bloco no `clientes.yaml` | Acrescente `slas:` ao cliente |
| `KeyError: 'nome'` ao ler os clientes | YAML mal indentado (um item sem `nome`) | Alinhe `slas:` e `trendmicro:` com `nome:`, sem `-` extra |
| `PermissionError` ao gravar o `.xlsx` | Arquivo aberto no Excel | Feche o arquivo e rode de novo |
| `Falha de conexão (MissingSchema)` no Trend Micro | URL sem `https://` | O código já acrescenta; confira se a variável está preenchida |
| `401` no Trend Micro | App ID/API key errados, ou relógio do PC fora de hora | Confira os valores e o horário |
| `Faltam no .env: TRENDMICRO_...` | Variável ausente ou prefixo digitado diferente | Confira o prefixo no `.env` e no `clientes.yaml` |
| Na comparação, tudo aparece como diferente | Formato de data diferente entre os arquivos | Confira o formato da coluna `Time` (dia/mês) |
