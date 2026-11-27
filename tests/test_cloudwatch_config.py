"""Valida nomes configurados e eventos sem depender de credenciais de verdade."""
from pathlib import Path
import sys
import json

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from classe_gerenciador import GerenciadorLog, ler_logs_cloudwatch


class CloudWatchFake:
    def __init__(self):
        self.sent = []
        self.filters = []

    def put_log_events(self, **kwargs):
        self.sent.append(kwargs)
        return {"ResponseMetadata": {"HTTPStatusCode": 200}}

    def filter_log_events(self, **kwargs):
        self.filters.append(kwargs)
        return {"events": []}


def test_env_config_cloudwatch(monkeypatch, tmp_path):
    fake = CloudWatchFake()
    import boto3
    monkeypatch.setattr(boto3, "client", lambda name, region_name: fake)
    monkeypatch.setenv("CLOUDWATCH_ATIVO", "1")
    monkeypatch.setenv("CLOUDWATCH_LOG_GROUP", "/PI/ciberseguranca")
    monkeypatch.setenv("CLOUDWATCH_LOG_STREAM", "streamlit-login")
    monkeypatch.setenv("AWS_REGION", "us-east-1")
    log = GerenciadorLog(str(tmp_path / "cloudwatch_test.log"))
    log.registrar("WARNING", "Tentativa de login inválida", "operador")
    assert len(fake.sent) == 1
    assert fake.sent[0]["logGroupName"] == "/PI/ciberseguranca"
    assert fake.sent[0]["logStreamName"] == "streamlit-login"
    payload = json.loads(fake.sent[0]["logEvents"][0]["message"])
    assert payload["nivel"] == "WARNING"
    assert payload["usuario"] == "operador"
    df = ler_logs_cloudwatch()
    assert df.empty
    assert fake.filters[0]["logStreamNames"] == ["streamlit-login"]
