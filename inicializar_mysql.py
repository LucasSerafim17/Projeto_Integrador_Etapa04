"""Cria SOMENTE tabelas do prefixo do projeto em `senai` e admin inicial.

É necessário configurar previamente o .env. Não cria nem apaga databases.
"""
from pathlib import Path
from dotenv import load_dotenv
load_dotenv(dotenv_path=Path(__file__).with_name('.env'))

from banco_dados import inicializar_banco, obter_engine, modo_banco, PREFIXO  # noqa: E402
from sqlalchemy import inspect


def main():
    if modo_banco() != 'mysql':
        raise SystemExit('Este script é exclusivo do MySQL. Use DB_MODE=mysql no .env.')
    nomes = ('usuarios', 'equipamentos', 'eventos_processo', 'medicoes', 'estado_processo', 'medicoes_opc')
    esperadas = [PREFIXO + x for x in nomes]
    print('Tabelas próprias do projeto:', ', '.join(esperadas))
    try:
        engine = obter_engine()
        existentes = set(inspect(engine).get_table_names())
        ja = [x for x in esperadas if x in existentes]
        if ja:
            print('Tabelas já existentes (não serão apagadas):', ', '.join(ja))
        inicializar_banco(modo_demo=False)
        confirmadas = set(inspect(engine).get_table_names())
        if not all(x in confirmadas for x in esperadas):
            raise RuntimeError('Nem todas as tabelas foram criadas.')
        print('Estrutura de tabelas disponível no servidor.')
        print('Se configurou ADMIN_INICIAL_USUARIO e ADMIN_INICIAL_SENHA, o administrador')
        print('foi criado SOMENTE se ainda não existia. Remova essas variáveis do .env.')
    except Exception as erro:
        print('Falha na inicialização:', type(erro).__name__)
        print('Confira permissões CREATE/SELECT/INSERT e o nome do database senai.')
        raise SystemExit(1) from None
    finally:
        obter_engine().dispose()


if __name__ == '__main__':
    main()
