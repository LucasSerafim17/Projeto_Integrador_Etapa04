# Projeto Integrador SENAI — Supervisório Industrial — MySQL + OPC UA + CloudWatch

**Versão completa das seis telas, baseada nos códigos de aula**, agora preparada para o **banco MySQL compartilhado `senai`**. Preserva autenticação com bcrypt, permissões, dashboards e CloudWatch da versão anterior. A aba **Processos agora usa por padrão o CLP via OPC UA** do Open Industry Project; a simulação Python continua disponível somente se selecionada explicitamente.

## Novidades da integração

- Conexão MySQL do SENAI (`10.189.87.231:3306`, database `senai`) por `.env`, sem senha embutida no código.
- Tabelas próprias prefixadas `pi_lserafim_` para não interferir com outros grupos.
- Tela Banco de Dados com **consultas SQL parametrizadas, `pd.read_sql()`**, `st.dataframe()` e filtros por **período, equipamento, evento e usuário** executados no banco.
- Gráficos consultando medições e eventos históricos diretamente no banco com Pandas.
- Login, cadastro e perfis armazenados no mesmo MySQL (hashes bcrypt).
- Scripts separados para **testar a conexão sem escrever**, **criar as tabelas** e **consultar no Workbench**.
- CloudWatch preservado: grupo `/PI/ciberseguranca` e fluxo `streamlit-login`.
- Novo `processo_opc.py` integrado ao `Classe_OPC.py` fornecido, com confirmação de comandos, leitura das sete tags e diagnóstico.
- Nova tabela `medicoes_opc` para velocidade em **m/s**, contador e meta reais, independente da antiga tabela em RPM/temperatura.
- Leitura de tela a cada 1 segundo e amostragem persistida por padrão a cada 5 segundos (somente enquanto a aba Processos está aberta).

## Instalação no Windows

1. Extraia a pasta e entre nela com CMD/PowerShell.
2. Crie/ative o ambiente virtual e instale as bibliotecas:

```bat
py -m venv .venv
.venv\Scripts\activate
python -m pip install -r requirements.txt
```

3. Configure o arquivo **`.env` na mesma pasta do `app.py`**. Se já existir um `.env` com chaves AWS, **NÃO sobrescreva**. Utilize `.env.example` apenas como referência e adicione as variáveis `DB_*`.

```ini
DB_MODE=mysql
DB_HOST=10.189.87.231
DB_PORT=3306
DB_NAME=senai
DB_USER=mysql
DB_PASSWORD=COLE_AQUI_A_SENHA_DO_PROFESSOR
DB_TABLE_PREFIX=pi_lserafim_
APP_MODO_DEMO=0
```

4. Teste a conexão (sem criar/alterar nada):

```bat
python testar_mysql.py
```

5. Para criar o primeiro administrador, defina temporariamente no `.env` os parâmetros `ADMIN_INICIAL_USUARIO` e `ADMIN_INICIAL_SENHA` (mínimo de 12 caracteres), execute:

```bat
python inicializar_mysql.py
```

   Depois remova essas duas linhas do `.env`.

6. Rode a aplicação:

```bat
python testar_opc.py
python -m streamlit run app.py
```

Abra `http://localhost:8501` e faça login com o usuário inicial criado no passo anterior. Antes do teste OPC, abra o **Open Industry Project**, ative seu servidor OPC UA e confirme a execução do programa do CLP. Veja `INTEGRACAO_OPC_UA.md` para configurar as tags.

### Acesso ao servidor do SENAI

A conexão usa endereço **privado**; o computador normalmente deve estar na rede da instituição ou numa VPN autorizada. O arquivo do professor explica como testar no MySQL Workbench. Este pacote não contém a senha. **Nunca publique o `.env`.**

### Sobre o SQLite anterior

MySQL passou a ser o **modo padrão**. Para trabalhar offline provisoriamente, configure `DB_MODE=sqlite`, e opcionalmente `DATABASE_URL=sqlite:///./dados_supervisorio.db`. O modo offline **não satisfaz** o requisito do professor de usar MySQL. Com `DB_MODE=mysql`, uma linha `DATABASE_URL=sqlite...` deixada no `.env` é ignorada. Contas demonstrativas só são criadas no modo SQLite com `APP_MODO_DEMO=1`, nunca no MySQL compartilhado.

## Organização dos arquivos

```text
Projeto_Integrador_MySQL_SENAI/
├── app.py                  # Aplicativo e navegação das 6 telas
├── telas.py                # Telas, consultas Pandas e gráficos
├── banco_dados.py          # SQLAlchemy, MySQL, tabelas e queries parametrizadas
├── autenticacao.py         # Login, bcrypt e permissões
├── classe_gerenciador.py   # Log local + AWS CloudWatch
├── simulador.py            # Simulação Python opcional para uso offline
├── processo_opc.py         # Adaptador OPC UA, comandos confirmados, leitura
├── Classe_OPC.py           # Classe OPC UA fornecida pelo grupo (python-opcua)
├── testar_opc.py           # Diagnóstico de conexão apenas por leitura
├── INTEGRACAO_OPC_UA.md   # Guia do CLP, tags, integração e histórico
├── plc/Main.st             # Código Structured Text fornecido
├── testar_mysql.py         # SELECT 1 e pd.read_sql sem escritas
├── inicializar_mysql.py    # Cria somente as tabelas prefixadas do grupo
├── testar_cloudwatch.py    # Teste separado da integração AWS existente
├── requirements.txt
├── .env.example             # Configuração de exemplo SEM senhas reais
├── .gitignore
├── INTEGRACAO_MYSQL.md     # Guia detalhado de conexão/validação
├── sql/
│   └── schema_senai.sql    # SQL opcional para MySQL Workbench
└── tests/
    ├── test_dados.py
    ├── test_consultas_sql.py
    └── test_cloudwatch_config.py
```

## Funcionalidades por tela

| Tela | O que faz |
|---|---|
| Login | Verifica hashes bcrypt no MySQL; envia logs de autenticação ao CloudWatch quando ativado |
| Processos | Comandos reais do CLP OPC UA, sete tags, animação, leitura de estado e salvamento em MySQL |
| Banco de Dados | Consulta diretamente MySQL com `pd.read_sql()` e aplica 4 filtros SQL; CSV |
| Gráficos | Lê dados OPC UA em m/s e peças ou, em modo offline, dados simulados separados |
| Cadastro de Usuários | Cria/edita/desativa contas e perfis no MySQL; exclusivo de admin |
| Monitoramento de Segurança | Lê `sistema.log` ou AWS CloudWatch e analisa tentativas de login |

## Observações importantes

- **OPC UA integrado no código.** A conexão com o Open Industry Project depende de servidor ativo, NodeIds corretos e teste na sua máquina. Não foi possível validar em um CLP real neste ambiente. A simulação Python permanece apenas em `PROCESSO_MODO=simulado`.
- O aplicativo não cria databases nem elimina tabelas, mas cria tabelas do prefixo indicado na primeira execução (se tiver permissão de CREATE).
- Não houve possibilidade de conexão real ao MySQL do SENAI ou à sua conta AWS neste ambiente. O código e as consultas são testados offline com SQLite; valide a ligação e a leitura/escrita na rede do SENAI.
- O servidor MySQL e sua conta são compartilhados; use dados acadêmicos fictícios, não informações pessoais sensíveis reais.
- Para implantação na internet, a autenticação didática exige controles adicionais: HTTPS, armazenamento seguro de sessões, revisão de permissões e segurança de rede.

## Documentação e testes

Leia primeiro `INTEGRACAO_MYSQL.md` para instruções do servidor, `.env`, Workbench e roteiro de validação com o professor.

```bat
python -m pytest -q
```

Os testes locais não usam credenciais verdadeiras nem executam consultas no servidor da escola.

## Integração da esteira no Open Industry Project

A tela `Processos` conecta ao endereço `opc.tcp://127.0.0.1:4843` e lê/escreve
`Start`, `Sensor`, `Motor`, `Velocidade`, `Reset`, `Quantidade` e `Limite`, dentro de
`ns=1;s=Program1.*` por padrão, reproduzindo seu programa standalone.
Se o projeto do CLP expõe o `PROGRAM Main` do arquivo `plc/Main.st`, altere
`OPC_PROGRAMA=Main` no `.env`. O diagnóstico verifica ambos em somente leitura.

```ini
PROCESSO_MODO=opc
OPC_URL=opc.tcp://127.0.0.1:4843
OPC_NAMESPACE=1
OPC_PROGRAMA=Program1
OPC_HISTORICO_INTERVALO=5
```

**Velocidade é m/s**, não RPM. O código OPC não fornece temperatura; a tela não
inventa nenhuma leitura de temperatura. Gráficos consultam a nova tabela
`pi_lserafim_medicoes_opc`; os eventos continuam em `pi_lserafim_eventos_processo`.

Teste de rede somente leitura: `python testar_opc.py`. Detalhes e diagnóstico em
`INTEGRACAO_OPC_UA.md`. NUNCA rode dois painéis independentes com botões de
controle concorrentes sem coordenar seus operadores.
