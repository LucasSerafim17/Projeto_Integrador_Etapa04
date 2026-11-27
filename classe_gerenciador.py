"""Gerenciador de logs baseado na aula: arquivo local e CloudWatch opcional."""
from __future__ import annotations

import json
import logging
import os
import sys
import time
from datetime import datetime

import pandas as pd


# Identificadores do grupo/fluxo criados no CloudWatch (Aula 03 do SENAI).
GRUPO_PADRAO = "/PI/ciberseguranca"
FLUXO_PADRAO = "streamlit-login"


def cloudwatch_ativo() -> bool:
    return os.getenv("CLOUDWATCH_ATIVO", "0").strip().lower() in ("1", "true", "yes", "on")


def _regiao_aws():
    """Aceita AWS_REGION do projeto ou AWS_DEFAULT_REGION da aula."""
    return os.getenv("AWS_REGION") or os.getenv("AWS_DEFAULT_REGION") or "us-east-1"


def _grupo_aws():
    return os.getenv("CLOUDWATCH_LOG_GROUP") or GRUPO_PADRAO


def _fluxo_aws():
    return os.getenv("CLOUDWATCH_LOG_STREAM") or FLUXO_PADRAO


class GerenciadorLog:
    def __init__(self, arquivo="sistema.log"):
        self.arquivo = os.path.abspath(arquivo)
        self.logger = logging.getLogger("supervisorio_industrial")
        self.logger.setLevel(logging.INFO)
        self.logger.propagate = False
        if not any(isinstance(h, logging.FileHandler) and h.baseFilename == self.arquivo
                   for h in self.logger.handlers):
            handler = logging.FileHandler(self.arquivo, encoding="utf-8")
            handler.setFormatter(logging.Formatter("%(asctime)s - %(levelname)s - %(message)s"))
            self.logger.addHandler(handler)

    @staticmethod
    def _limpar(texto) -> str:
        return str(texto).replace("\n", " ").replace("\r", " ").replace(" - ", " / ")[:300]

    def registrar(self, nivel: str, mensagem: str, usuario: str = "sistema") -> bool:
        """Registra localmente; retorna True somente se a AWS aceitar o evento."""
        nivel = nivel.upper()
        if nivel not in ("INFO", "WARNING", "ERROR", "CRITICAL"):
            nivel = "INFO"
        texto = f"{self._limpar(mensagem)} | usuário: {self._limpar(usuario)}"
        self.logger.log(getattr(logging, nivel), texto)
        if cloudwatch_ativo():
            return self._enviar_cloudwatch(nivel, self._limpar(mensagem), self._limpar(usuario))
        return False

    def _enviar_cloudwatch(self, nivel, mensagem, usuario) -> bool:
        """Requer grupo e fluxo de logs previamente existentes e permissão IAM."""
        try:
            import boto3
            grupo = _grupo_aws()
            fluxo = _fluxo_aws()
            cliente = boto3.client("logs", region_name=_regiao_aws())
            resposta = cliente.put_log_events(
                logGroupName=grupo,
                logStreamName=fluxo,
                logEvents=[{"timestamp": int(time.time() * 1000),
                            "message": json.dumps({"nivel": nivel, "mensagem": mensagem,
                                                   "usuario": usuario}, ensure_ascii=False)}],
            )
            status = resposta.get("ResponseMetadata", {}).get("HTTPStatusCode")
            if status != 200 or resposta.get("rejectedLogEventsInfo"):
                raise RuntimeError("Evento recusado ou resposta HTTP inesperada")
            return True
        except Exception as erro:
            # Evita expor tokens, chaves ou dados da requisição nos logs.
            codigo = getattr(erro, "response", {}).get("Error", {}).get("Code", "")
            detalhe = type(erro).__name__ + (f" ({codigo})" if codigo else "")
            destino = f"{_regiao_aws()} / {_grupo_aws()} / {_fluxo_aws()}"
            aviso = f"Falha no envio ao CloudWatch: {detalhe} | destino: {destino}"
            self.logger.error("%s", self._limpar(aviso))
            print(aviso, file=sys.stderr, flush=True)
            return False


def ler_logs_local(arquivo="sistema.log") -> pd.DataFrame:
    colunas = ["data", "nivel", "mensagem"]
    if not os.path.exists(arquivo):
        return pd.DataFrame(columns=colunas)
    registros = []
    with open(arquivo, "r", encoding="utf-8", errors="replace") as f:
        for linha in f:
            partes = linha.strip().split(" - ", 2)
            if len(partes) == 3:
                registros.append(dict(zip(colunas, partes)))
    return pd.DataFrame(registros, columns=colunas)


def ler_logs_cloudwatch(limite: int = 500) -> pd.DataFrame:
    """Consulta simplificada dos eventos CloudWatch. Requer permissões IAM."""
    import boto3
    client = boto3.client("logs", region_name=_regiao_aws())
    resp = client.filter_log_events(
        logGroupName=_grupo_aws(),
        logStreamNames=[_fluxo_aws()],
        limit=min(limite, 1000),
    )
    linhas = []
    for item in resp.get("events", []):
        try:
            evento = json.loads(item["message"])
            nivel = evento.get("nivel", "INFO")
            mensagem = f'{evento.get("mensagem", "")} | usuário: {evento.get("usuario", "sistema")}'
        except (ValueError, TypeError):
            nivel, mensagem = "INFO", item.get("message", "")
        linhas.append({"data": datetime.fromtimestamp(item["timestamp"] / 1000),
                       "nivel": nivel, "mensagem": mensagem})
    return pd.DataFrame(linhas, columns=["data", "nivel", "mensagem"])
