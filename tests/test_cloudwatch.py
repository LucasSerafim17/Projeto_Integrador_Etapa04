import json
import logging
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from botocore.exceptions import ClientError
from classe_gerenciador import GerenciadorLog


class CloudWatchTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.path = Path(self.temp.name) / "sistema.log"
        self.log = GerenciadorLog(str(self.path))
        self.env = patch.dict(os.environ, {"CLOUDWATCH_ATIVO": "1", "AWS_REGION": "us-east-1", "CLOUDWATCH_LOG_GROUP": "/PI/ciberseguranca", "CLOUDWATCH_LOG_STREAM": "streamlit-login"})
        self.env.start()

    def tearDown(self):
        self.env.stop()
        for handler in self.log.logger.handlers[:]:
            if isinstance(handler, logging.FileHandler) and handler.baseFilename == str(self.path):
                self.log.logger.removeHandler(handler)
                handler.close()
        self.temp.cleanup()

    @patch("boto3.client")
    def test_login_logout(self, factory):
        client = factory.return_value
        client.put_log_events.return_value = {"ResponseMetadata": {"HTTPStatusCode": 200}}
        for nivel, mensagem in [("INFO", "Login realizado"), ("WARNING", "Tentativa de login inválida"), ("INFO", "Logout realizado")]:
            self.assertTrue(self.log.registrar(nivel, mensagem, "admin"))
            payload = client.put_log_events.call_args.kwargs
            self.assertEqual(payload["logGroupName"], "/PI/ciberseguranca")
            self.assertEqual(payload["logStreamName"], "streamlit-login")
            self.assertEqual(json.loads(payload["logEvents"][0]["message"]), {"nivel": nivel, "mensagem": mensagem, "usuario": "admin"})
        factory.assert_called_with("logs", region_name="us-east-1")
        self.assertIn("Logout realizado", self.path.read_text(encoding="utf-8"))

    @patch("boto3.client")
    def test_desabilitado(self, factory):
        os.environ["CLOUDWATCH_ATIVO"] = "0"
        self.assertFalse(self.log.registrar("INFO", "Login realizado", "admin"))
        factory.assert_not_called()
        self.assertIn("Login realizado", self.path.read_text(encoding="utf-8"))

    @patch("boto3.client")
    def test_falha(self, factory):
        factory.return_value.put_log_events.side_effect = ClientError({"Error": {"Code": "ExpiredTokenException", "Message": "token expirado"}}, "PutLogEvents")
        self.assertFalse(self.log.registrar("INFO", "Login realizado", "admin"))
        self.assertIn("ExpiredTokenException", self.path.read_text(encoding="utf-8"))

    @patch("boto3.client")
    def test_rejeicao(self, factory):
        factory.return_value.put_log_events.return_value = {"ResponseMetadata": {"HTTPStatusCode": 200}, "rejectedLogEventsInfo": {"tooOldLogEventEndIndex": 0}}
        self.assertFalse(self.log.registrar("INFO", "Login realizado", "admin"))


if __name__ == "__main__":
    unittest.main()
