"""Teste de envio ao CloudWatch conforme a Aula 03 do SENAI.

Execute na pasta do app, após configurar o .env com credenciais AWS.
"""
from pathlib import Path
import json
import time

import boto3
from dotenv import load_dotenv

from classe_gerenciador import _regiao_aws, _grupo_aws, _fluxo_aws

load_dotenv(dotenv_path=Path(__file__).with_name(".env"))


def main():
    regiao = _regiao_aws()
    grupo = _grupo_aws()
    fluxo = _fluxo_aws()
    print(f"Destino: {grupo} / {fluxo} ({regiao})")
    try:
        cliente = boto3.client("logs", region_name=regiao)
        resposta = cliente.put_log_events(
            logGroupName=grupo,
            logStreamName=fluxo,
            logEvents=[{
                "timestamp": int(time.time() * 1000),
                "message": json.dumps({
                    "nivel": "INFO",
                    "mensagem": "Teste de conexão CloudWatch - Projeto Integrador",
                    "usuario": "teste_cloudwatch",
                }, ensure_ascii=False),
            }],
        )
    except Exception as erro:
        print(f"Falha no envio ao CloudWatch: {type(erro).__name__}: {erro}")
        raise SystemExit(1)
    print("Evento enviado à API do CloudWatch. Confirme o registro no console AWS.")
    print("HTTP:", resposta.get("ResponseMetadata", {}).get("HTTPStatusCode", "sem status"))


if __name__ == "__main__":
    main()
