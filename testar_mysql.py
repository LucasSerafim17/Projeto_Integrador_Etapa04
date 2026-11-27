"""Teste SEM escrita no banco SENAI. Lê .env no diretório deste arquivo.

Verifica as duas abordagens mostradas pelo professor: mysql.connector e
SQLAlchemy + PyMySQL + Pandas. Não imprime nenhuma credencial.
"""
import os
from pathlib import Path

import pandas as pd
import mysql.connector
from dotenv import load_dotenv
from sqlalchemy import text

load_dotenv(dotenv_path=Path(__file__).with_name('.env'))

from banco_dados import obter_engine, modo_banco, PREFIXO  # noqa: E402


def main():
    if modo_banco() != 'mysql':
        raise SystemExit('Configure DB_MODE=mysql no .env para testar o servidor da escola.')
    configuracao = {
        'host': os.getenv('DB_HOST', '10.189.87.231'),
        'port': int(os.getenv('DB_PORT', '3306')),
        'database': os.getenv('DB_NAME', 'senai'),
        'user': os.getenv('DB_USER', 'mysql'),
        'password': os.getenv('DB_PASSWORD', ''),
        'connection_timeout': 7,
    }
    if not configuracao['password'] or configuracao['password'] == 'INSIRA_A_SENHA_DO_MATERIAL_DO_PROFESSOR':
        raise SystemExit('Preencha DB_PASSWORD no seu .env, conforme o material do professor.')
    print(f"Destino: {configuracao['host']}:{configuracao['port']}/{configuracao['database']}")
    print('Testando mysql.connector (somente SELECT 1)...')
    try:
        conexao = mysql.connector.connect(**configuracao)
        try:
            cursor = conexao.cursor()
            cursor.execute('SELECT 1')
            print('mysql.connector: OK ->', cursor.fetchone()[0])
            cursor.close()
        finally:
            conexao.close()
        print('Testando SQLAlchemy + pd.read_sql...')
        with obter_engine().connect() as con:
            df = pd.read_sql(text('SELECT DATABASE() AS banco, 1 AS conexao'), con=con)
        print('Pandas:', df.to_dict(orient='records'))
        print('Prefixo de tabelas do projeto:', PREFIXO)
        print('Conexão de leitura confirmada. NÃO foram criadas tabelas.')
    except Exception as erro:
        print('FALHA:', type(erro).__name__)
        print('Confirme: acesso à rede/VPN SENAI; IP/porta; credenciais; permissões de leitura.')
        raise SystemExit(1) from None
    finally:
        obter_engine().dispose()


if __name__ == '__main__':
    main()
