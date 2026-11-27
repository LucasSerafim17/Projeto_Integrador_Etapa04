"""Valida consulta Pandas/SQL parametrizada usando SQLite TEMPORÁRIO.
NÃO conecta ao SENAI e NÃO precisa de AWS, Streamlit ou credenciais.
"""
from datetime import date, datetime, timedelta
from pathlib import Path
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

@pytest.fixture
def banco_temporario(monkeypatch, tmp_path):
    monkeypatch.setenv("DB_MODE", "sqlite")
    monkeypatch.setenv("APP_MODO_DEMO", "0")
    monkeypatch.setenv("DATABASE_URL", "sqlite:///" + str(tmp_path / "consultas.db"))
    monkeypatch.delenv("ADMIN_INICIAL_USUARIO", raising=False)
    monkeypatch.delenv("ADMIN_INICIAL_SENHA", raising=False)
    from banco_dados import obter_engine, inicializar_banco
    obter_engine.cache_clear()
    inicializar_banco(modo_demo=False)
    yield
    obter_engine().dispose()
    obter_engine.cache_clear()


def test_tabelas_sao_prefixadas(banco_temporario):
    from sqlalchemy import inspect
    from banco_dados import obter_engine, PREFIXO
    nomes = inspect(obter_engine()).get_table_names()
    assert len(nomes) == 6
    assert all(nome.startswith(PREFIXO) for nome in nomes)
    assert "usuarios" not in nomes


def test_filtros_sao_aplicados_no_sql(banco_temporario):
    from banco_dados import (registrar_evento, consultar_eventos_dataframe,
                             resumo_eventos, opcoes_filtro_eventos)
    registrar_evento("Motor 01", "Motor ligado", "operador01")
    registrar_evento("Sensor 01", "Sensor acionado", "sistema")
    registrar_evento("Motor 01", "Motor desligado", "operador01")
    inicio, fim = resumo_eventos()
    assert inicio == fim == date.today()
    opcoes = opcoes_filtro_eventos()
    assert "Motor 01" in opcoes["Equipamento"]
    df = consultar_eventos_dataframe(inicio=date.today(), fim=date.today(),
                                    equipamento="Motor 01", usuario="operador01")
    assert len(df) == 2
    assert set(df["Equipamento"]) == {"Motor 01"}
    assert len(consultar_eventos_dataframe(evento="Sensor acionado")) == 1
    assert len(consultar_eventos_dataframe(limite=1)) == 1
    # Não deve permitir alterar a consulta SQL via um valor digitado no filtro.
    assert consultar_eventos_dataframe(usuario="' OR 1=1 --").empty
    assert consultar_eventos_dataframe(inicio=date.today() - timedelta(days=5),
                                      fim=date.today() - timedelta(days=1)).empty


def test_graficos_consultam_medicoes_persistidas(banco_temporario):
    from banco_dados import consultar_medicoes_dataframe
    from simulador import executar_comando, atualizar_simulacao
    assert executar_comando("ligar", "operador01")[0] is True
    atualizar_simulacao()
    df = consultar_medicoes_dataframe(inicio=date.today(), fim=date.today())
    assert len(df) >= 1
    assert "Temperatura (°C)" in df.columns
    assert df["Velocidade (RPM)"].iloc[-1] == 600
