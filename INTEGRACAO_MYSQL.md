# Integração MySQL — SENAI / Projeto Integrador

Este guia complementa `README.md` e as aulas fornecidas pelo professor:

- [Enunciado oficial do PI](https://tarry-minute-1d3.notion.site/PI-2-Semestre-Eng-Adapt-415b70973a9f807ebc72f2b939faf94f)
- [Instalação do MySQL](https://tarry-minute-1d3.notion.site/1-Instalando-o-MySQL-2ffb70973a9f800b8ab0e7a98fd518cc)
- [Acesso ao servidor do SENAI](https://tarry-minute-1d3.notion.site/Acessando-o-Banco-de-Dados-do-Servidor-416b70973a9f80a28e37d3fd2b1d63be)
- [Conectando Python ao MySQL](https://tarry-minute-1d3.notion.site/Conectando-Python-ao-MySQL-416b70973a9f809bb63ee2bbe25c42ee)

## Atenção ao banco compartilhado

O `senai` é compartilhado pela turma. Este projeto utiliza o prefixo **`pi_lserafim_`** para evitar nomes genéricos como `usuarios`. Configure outro prefixo para seu grupo **antes de criar tabelas**, se necessário. O código não contém exclusões de tabelas nem cria novos databases. Se o mesmo prefixo já estiver em uso por outro grupo, escolha outro antes de executar.

## 1. Preservar o .env com as credenciais AWS

**Não sobrescreva** o `.env` já existente na sua máquina. O pacote não inclui `.env` real. Abra seu `.env` e adicione ou substitua apenas:

```ini
DB_MODE=mysql
DB_HOST=10.189.87.231
DB_PORT=3306
DB_NAME=senai
DB_USER=mysql
DB_PASSWORD=COLE_AQUI_A_SENHA_FORNECIDA_PELO_PROFESSOR
DB_TABLE_PREFIX=pi_lserafim_
APP_MODO_DEMO=0
```

Se houver uma linha antiga `DATABASE_URL=sqlite:///...`, ela **não será usada** em `DB_MODE=mysql`; você pode removê-la para evitar confusão. Mantenha intactas as variáveis `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`, `AWS_SESSION_TOKEN`, `CLOUDWATCH_*` já configuradas. Não envie esse arquivo ao GitHub, por e-mail ou para colegas.

O IP fornecido é um endereço privado: normalmente requer acesso à rede do laboratório ou conexão remota **autorizada** pela escola.

## 2. Instalar dependências (Windows)

```bat
py -m venv .venv
.venv\Scripts\activate
python -m pip install -r requirements.txt
```

Se o ambiente virtual já existe, use-o; apenas atualize as dependências.

## 3. Testar conexão SEM alterar o servidor

```bat
python testar_mysql.py
```

O script testa **mysql.connector** (com `SELECT 1`) e SQLAlchemy/PyMySQL com `pd.read_sql`, conforme a aula. Não cria nenhuma tabela.

Se receber erro de timeout, confira a rede/VPN institucional. Se receber erro de autenticação, confira usuário/senha. Se receber erro de privilégio, consulte o professor.

## 4. Criar tabelas do grupo

Defina temporariamente estas linhas no `.env` para ter um administrador inicial (escolha senha forte e diferente das contas demo):

```ini
ADMIN_INICIAL_USUARIO=admin_lucas
ADMIN_INICIAL_SENHA=CRIE_UMA_SENHA_FORTE_COM_12_OU_MAIS_CARACTERES
```

Então execute:

```bat
python inicializar_mysql.py
```

Isso cria somente as 6 tabelas com seu prefixo (se ainda não existirem) e o administrador inicial (se ainda não existir). **Remova as duas linhas `ADMIN_INICIAL_*` do `.env` depois do primeiro uso.**

Alternativa: no Workbench, execute `sql/schema_senai.sql`; em seguida execute `python inicializar_mysql.py` para criar o estado inicial e o usuário administrador.

## 5. Executar as 6 telas

```bat
python -m streamlit run app.py
```

Entre com **seu administrador inicial**, não com `admin/admin123`. No modo MySQL, as contas didáticas não são criadas.

### Verificar os requisitos do professor

1. Configure e teste `OPC_URL` com `python testar_opc.py`; em **Processos**, ligue a esteira, altere a velocidade em m/s e desligue. O modo padrão é OPC UA.
2. Entre em **Banco de Dados**. Veja as colunas `Data/Hora`, `Equipamento`, `Evento` e `Usuário`, filtre por período/equipamento/evento/usuário e exporte CSV.
3. Entre em **Gráficos**. Confira se as leituras persistidas aparecem mesmo após reiniciar o Streamlit.
4. No Workbench, use `USE senai;` e execute:

```sql
SELECT * FROM pi_lserafim_eventos_processo ORDER BY data_hora DESC LIMIT 20;
SELECT * FROM pi_lserafim_medicoes_opc ORDER BY data_hora DESC LIMIT 20;
SELECT nome, perfil, ativo FROM pi_lserafim_usuarios;
```

Os eventos operacionais são armazenados no **servidor MySQL**. Com `PROCESSO_MODO=opc`, os estados, a velocidade e a contagem vêm diretamente do CLP; a tabela `medicoes_opc` guarda valores em m/s, não RPM. O modo `simulado` é explicitamente opcional para testes offline e continua usando a tabela antiga `medicoes`. Veja `INTEGRACAO_OPC_UA.md`.

## 6. CloudWatch preservado

O pacote continua usando o Log Group `/PI/ciberseguranca` e o Log Stream `streamlit-login` com o seu `.env` já configurado. Verifique separadamente com `python testar_cloudwatch.py`. O banco MySQL armazena **eventos operacionais**; CloudWatch concentra **logs de segurança**.

## Observações de segurança e limitações

- O banco da escola pode ser acessível por mais de um grupo. Nunca armazene senhas em texto simples; a aplicação usa bcrypt para hashes.
- Não publique o endereço do servidor, senha, arquivo `.env` ou dados de usuários em repositórios públicos.
- Se você já criou tabelas com nomes distintos, o aplicativo não migra dados automaticamente. É necessário planejar a migração antes de reutilizar tabelas antigas.
- Não houve teste real no servidor do SENAI neste ambiente; valide acesso, permissão de escrita e compatibilidade na rede autorizada.
- Evite expor esse Streamlit publicamente. O exemplo de autenticação por sessão é didático e não substitui uma infraestrutura de produção segura.
