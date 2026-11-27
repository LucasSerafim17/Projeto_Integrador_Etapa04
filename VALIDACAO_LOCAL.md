# Registro dos testes realizados na entrega MySQL + OPC UA

**Data da preparação:** 27/11/2026

Comando: `python -m pytest -q`

Resultado observado: **14 testes aprovados** (em SQLite temporário, para testar as consultas SQL, o controle da simulação e as operações dos usuários sem acesso ao servidor da escola).

Abrangência:

1. Estado inicial e identificação de tabelas do projeto com prefixo exclusivo.
2. Registro de motor ligado, desligado, alterações e medição.
3. Cadastro e edição de usuários.
4. Impedimento de desativar o último administrador.
5. Consulta ao histórico por filtros de período, equipamento, evento e usuário, aplicada diretamente no SQL.
6. Rejeição de texto de filtro que tenta modificar a expressão SQL (parâmetros vinculados).
7. Leitura de medições persistidas por `pd.read_sql()` para gráficos.
8. Configuração do envio/leitura do CloudWatch com cliente `boto3` simulado.
9. NodeIds OPC UA e leitura dos sete estados do CLP simulado por objeto falso.
10. Comandos de ligar, desligar, resetar contador, alterar limite e velocidade em m/s.
11. Bloqueio de partida em meta atingida e rearme explícito de `Start`.
12. Falha de confirmação de comando sem indicação falsa de sucesso.
13. Persistência e filtragem de medições OPC UA separadas das antigas medições RPM/temperatura.
14. Amostragem com limite de frequência e criação de eventos de sensor, peças e meta atingida.

O teste retornou avisos `DeprecationWarning` do adaptador datetime do SQLite da versão atual do Python; não houve falha.

**O que NÃO foi validado nesta execução:**

- Conexão de rede ao MySQL `10.189.87.231:3306` (rede privada institucional; credenciais reais não incluídas).
- Permissões reais de criação/leitura/escrita no `senai`.
- Execução visual interativa em Streamlit (as dependências não estavam instaladas no ambiente de validação e a instalação pela internet não estava disponível).
- Transmissão para AWS CloudWatch com suas credenciais reais (somente teste automatizado com cliente simulado).
- Comunicação real com o servidor OPC UA local (testes automatizados utilizaram cliente falso, não Open Industry Project).

Para comprovação acadêmica no laboratório, siga `INTEGRACAO_MYSQL.md`, execute os scripts de conexão, abra o Workbench e capture as telas de consultas SQL e do Streamlit funcionando.
