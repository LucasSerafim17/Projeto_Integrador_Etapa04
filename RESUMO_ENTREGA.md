# Entrega integrada — Projeto Integrador SENAI (27/11/2026)

## O que foi integrado

O programa Streamlit da esteira (`app(20261127-231100).py`) foi adaptado à tela
**Processos** do sistema principal, sem executar um segundo `st.set_page_config`
e sem substituir o `app.py` responsável pelo login e pela navegação.
A classe `Conexao_Opc` foi incorporada no arquivo `Classe_OPC.py`.
O código Structured Text enviado foi preservado em `plc/Main.st`.

- **Login:** MySQL, bcrypt e permissões preservados.
- **Processos:** leitura OPC UA das sete tags, comandos confirmados, animação e diagnóstico.
- **Banco de Dados:** registros de comandos e mudanças do CLP no MySQL, com filtros SQL e Pandas.
- **Gráficos:** velocidade **m/s**, contador, limite e eventos históricos do OPC UA.
- **Cadastro:** mesmos perfis e recursos existentes.
- **Segurança:** logs locais e AWS CloudWatch preservados.

## Iniciar no Windows

1. Extraia o ZIP, abra CMD na pasta do projeto, e use seu `.env` **existente**.
   Não substitua suas senhas AWS/MySQL pela versão demonstrativa `.env.example`.
2. Adicione `PROCESSO_MODO=opc`, `OPC_URL=opc.tcp://127.0.0.1:4843`,
   `OPC_NAMESPACE=1`, `OPC_PROGRAMA=Program1` no `.env`.
3. Instale dependências: `python -m pip install -r requirements.txt`.
4. Inicie o Open Industry Project com o programa da esteira e o servidor OPC UA.
5. Execute `python testar_opc.py` (apenas leitura).
6. Teste o MySQL: `python testar_mysql.py`. Se preciso, inicialize com
   `python inicializar_mysql.py` (cria somente tabelas com prefixo do projeto).
7. Inicie: `python -m streamlit run app.py`.

### Avisos importantes

- O código do CLP fornecido declara `PROGRAM Main`, mas o app que você enviou
  usa `Program1` no NodeId. Use o nome efetivo do servidor, que pode ser
  diagnosticado pela tela Processos ou por `python testar_opc.py`.
- Velocidade do OPC UA = **m/s**. A velocidade antiga simulada era em RPM.
  Históricos foram separados para não misturar medidas incompatíveis.
- A lista das sete tags do CLP não inclui temperatura; o modo OPC não gera
  temperatura fictícia. O modo `simulado` só é usado se explicitamente escolhido.
- Banco SENAI e CloudWatch **não foram acessados** pela execução de testes local.
- Foram aprovados **14 testes automáticos offline**, usando cliente OPC falso e
  SQLite temporário (validação lógica; não comprova conectividade física).
- A coleta histórica depende da tela Processos estar aberta. Para aquisição
  24/7, seria necessário um processo coletor independente em etapa futura.

Veja também `INTEGRACAO_OPC_UA.md`, `INTEGRACAO_MYSQL.md` e `README.md`.
