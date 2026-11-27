# Integração Open Industry Project → OPC UA → Supervisório Streamlit → MySQL

Esta versão integra à tela **Processos** do projeto principal o programa de esteira entregue pelo grupo: `app(20261127-231100).py`, `Classe_OPC(9).py`, `Main(1).st` e `requirements(7).txt`.

## O que foi mantido

- Login com bcrypt e três perfis, sem alteração de credenciais.
- Seis telas do projeto: Login, Processos, Banco de Dados, Gráficos, Cadastro e Monitoramento de Segurança.
- Banco MySQL `senai` com prefixo do grupo, consultas SQL parametrizadas e `pd.read_sql()`.
- CloudWatch com grupo `/PI/ciberseguranca` e stream `streamlit-login`.
- Motor, sensores e esteira desenhados com HTML/CSS, agora **alimentados pelos valores OPC UA**.

## Tags do programa fornecido

| Variável | NodeId padrão | Direção | Tipo OPC UA | Uso |
|---|---|---|---|---|
| Start | `ns=1;s=Program1.Start` | leitura/escrita | Boolean | partida/parada da esteira |
| Sensor | `ns=1;s=Program1.Sensor` | leitura | Boolean | caixa detectada |
| Motor | `ns=1;s=Program1.Motor` | leitura | Boolean | estado confirmado do CLP |
| Velocidade | `ns=1;s=Program1.Velocidade` | leitura/escrita | Float (REAL) | velocidade em **m/s** |
| Reset | `ns=1;s=Program1.Reset` | escrita/pulso e leitura | Boolean | zerar contador |
| Quantidade | `ns=1;s=Program1.Quantidade` | leitura | Int16 (INT) | total de caixas detectadas |
| Limite | `ns=1;s=Program1.Limite` | leitura/escrita | Int16 (INT) | meta de produção |

**Atenção:** o arquivo Structured Text enviado declara `PROGRAM Main`, mas o aplicativo OPC que já funcionava foi escrito para `Program1`. Mantenha `Program1` se for o NodeId efetivo que seu servidor OPC UA fornece. Se o servidor expõe `Main.Start` etc., altere `OPC_PROGRAMA=Main` no `.env`. Não adivinhe a partir apenas do nome do arquivo.

## 1. Configuração do .env

**Não apague nem sobrescreva o seu `.env` existente** com senhas MySQL e credenciais AWS. Acrescente ou revise as linhas:

```ini
# Conexão ao CLP do Open Industry Project
PROCESSO_MODO=opc
OPC_URL=opc.tcp://127.0.0.1:4843
OPC_NAMESPACE=1
OPC_PROGRAMA=Program1
OPC_HISTORICO_INTERVALO=5
OPC_VELOCIDADE_MAX_MS=10
```

`127.0.0.1` funciona quando o servidor OPC e o Streamlit estão no **mesmo computador**. Se o programa for executado em outro PC, use o endereço acessível do computador com Open Industry Project, configure rede/firewall apropriadamente e utilize somente rede autorizada. Não publique o endpoint de controle do CLP na internet.

`OPC_HISTORICO_INTERVALO` controla a frequência, em segundos, de persistência no MySQL. A tela continua lendo os sinais aproximadamente a cada 1 segundo. A coleta é iniciada quando a tela Processos está aberta; não é uma aquisição contínua em segundo plano.

`PROCESSO_MODO=simulado` habilita explicitamente a simulação antiga (RPM/temperatura) apenas para teste offline. **Quando `PROCESSO_MODO=opc` e o CLP falha, o programa mostra erro: ele não substitui os dados reais por números fictícios.**

## 2. Instalar dependências

```bat
cd CAMINHO_DA_PASTA_DO_PROJETO
.venv\Scripts\activate
python -m pip install -r requirements.txt
```

O pacote `opcua` é necessário para a classe original `Conexao_Opc`.

## 3. Testar a comunicação sem modificar o CLP

1. Inicie o Open Industry Project e carregue o programa da esteira.
2. Habilite e confirme o servidor OPC UA na porta configurada.
3. Execute no CMD/PowerShell:

```bat
python testar_opc.py
```

Este script faz apenas **leituras** e não liga a esteira, não altera parâmetros nem aciona Reset. Se falhar, confira o servidor, o NodeId, o namespace, a rede, e utilize o diagnóstico. A tela Processos também possui **Diagnóstico OPC UA** com `Program1` e `Main` para checagem em somente leitura.

## 4. Inicializar banco e executar aplicação

Se ainda não inicializou o projeto no MySQL:

```bat
python testar_mysql.py
python inicializar_mysql.py
```

O script agora cria **seis tabelas prefixadas**: cinco da versão anterior e `pi_lserafim_medicoes_opc`, sem eliminar nem alterar tabelas existentes. No banco compartilhado `senai`, respeite o prefixo de seu grupo. Se não existir administrador, veja `INTEGRACAO_MYSQL.md`.

Depois execute:

```bat
python -m streamlit run app.py
```

Acesse Login e entre com o seu usuário ativo. A aba **Processos** é agora a esteira conectada ao CLP.

## 5. Comandos, feedback e registro

- **Ligar esteira:** verifica Reset e meta; se necessário baixa Start para rearmar e depois escreve TRUE. Só exibe sucesso após confirmar `Start=True` e `Motor=True`.
- **Desligar:** escreve Start FALSE e espera `Motor=False`.
- **Zerar contador:** envia pulso TRUE/FALSE em Reset e confirma que a tag foi liberada; confira o novo valor de Quantidade no painel.
- **Limite:** envia um `INT` e verifica o retorno do CLP.
- **Velocidade:** envia `REAL` com unidade m/s e confirma tolerando a precisão IEEE-754.

Ações confirmadas registram o usuário, equipamento, evento e horário na tabela `pi_lserafim_eventos_processo`. A leitura do CLP gera amostras em `pi_lserafim_medicoes_opc` e também registra alterações detectadas de sensor/contagem e parada por meta. Mensagens de erro ou comandos recusados ficam no log do sistema; uma falha de MySQL é apresentada separadamente de um comando OPC UA já confirmado.

## 6. Consultar pelo Workbench (somente tabelas do seu grupo)

```sql
USE senai;
SELECT data_hora, equipamento, evento, usuario, detalhes
FROM pi_lserafim_eventos_processo ORDER BY data_hora DESC LIMIT 30;
SELECT data_hora, motor_ligado, sensor_ativo, velocidade_ms, quantidade, limite
FROM pi_lserafim_medicoes_opc ORDER BY data_hora DESC LIMIT 30;
```

Na aba **Banco de Dados** do Streamlit, os filtros por data, equipamento, evento e usuário ainda operam por SQL com `pd.read_sql`. Na aba **Gráficos**, quando `PROCESSO_MODO=opc`, as curvas vêm de `medicoes_opc`, em m/s/peças/meta. A temperatura foi removida do painel OPC porque a lista de variáveis fornecida **não possui uma tag de temperatura**.

## 7. O que é validado e o que depende da sua máquina

- Testes locais automatizados usam um CLP falso (mock) e SQLite temporário. Isso confirma a organização da lógica e a gravação de dados sem enviar comandos a um CLP de verdade.
- Os testes **não** confirmam conectividade ao servidor `opc.tcp://127.0.0.1:4843`, permissões dos NodeIds, fiação/sensores, nem o tempo real de reação do CLP. Isso exige executar o Open Industry Project com seu programa carregado.
- Não exponha o acesso OPC UA publicamente. Os comandos são didáticos e devem respeitar a lógica e as permissões de segurança industrial do simulador.
