"""Testes isolados de OPC UA e persistência, sem hardware, rede nem credenciais."""
from pathlib import Path
import sys
import struct
from datetime import date

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


class CLPFalso:
    """Simula apenas a API da classe OPC fornecida (não o hardware real)."""
    def __init__(self):
        self.prefix = "ns=1;s=Program1."
        self.valores = {
            self.prefix + "Start": False,
            self.prefix + "Sensor": False,
            self.prefix + "Motor": False,
            self.prefix + "Velocidade": 0.5,
            self.prefix + "Reset": False,
            self.prefix + "Quantidade": 0,
            self.prefix + "Limite": 10,
        }
        self.escritas = []

    def leitura_varios(self, nodes):
        return {t: self.valores[t] for t in nodes}

    def escrita_bool(self, node, valor):
        self.escritas.append((node, valor))
        self.valores[node] = valor
        if node.endswith(".Start"):
            self.valores[self.prefix + "Motor"] = (valor and
                self.valores[self.prefix + "Quantidade"] < self.valores[self.prefix + "Limite"])
        return True

    def escrita_int(self, node, valor):
        self.escritas.append((node, valor))
        self.valores[node] = valor
        return True

    def escrita_float(self, node, valor):
        # O CLP retorna um IEEE-754 REAL de 32 bits.
        valor_real = struct.unpack("<f", struct.pack("<f", valor))[0]
        self.escritas.append((node, valor_real))
        self.valores[node] = valor_real
        return True

    def pulso_bool(self, node, duracao=0.25):
        self.escritas.extend([(node, True), (node, False)])
        self.valores[self.prefix + "Reset"] = False
        self.valores[self.prefix + "Quantidade"] = 0
        return True

    def confirmar(self, esperados, timeout=4.0):
        for node, value in esperados.items():
            if self.valores[node] != value:
                raise TimeoutError(f"Nó não confirmado: {node}")
        return {node: self.valores[node] for node in esperados}


def test_tags_origem_de_dados(monkeypatch):
    monkeypatch.setenv("OPC_NAMESPACE", "1")
    monkeypatch.setenv("OPC_PROGRAMA", "Program1")
    monkeypatch.setenv("OPC_URL", "opc.tcp://127.0.0.1:4843")
    from processo_opc import tags_opc, ler_variaveis
    t = tags_opc()
    assert t["velocidade"] == "ns=1;s=Program1.Velocidade"
    dados = ler_variaveis(CLPFalso())
    assert dados["motor_ligado"] is False
    assert dados["velocidade_ms"] == pytest.approx(0.5)
    assert dados["limite"] == 10


def test_comandos_e_confirmacao(monkeypatch):
    monkeypatch.setenv("OPC_NAMESPACE", "1")
    monkeypatch.setenv("OPC_PROGRAMA", "Program1")
    monkeypatch.setenv("OPC_VELOCIDADE_MAX_MS", "10")
    from processo_opc import executar_comando_opc
    fake = CLPFalso()
    assert executar_comando_opc("ligar", cliente=fake)[0] == "Esteira ligada"
    assert fake.valores[fake.prefix + "Motor"] is True
    assert executar_comando_opc("velocidade", 1.9, cliente=fake)[0] == "Velocidade alterada"
    assert fake.valores[fake.prefix + "Velocidade"] == pytest.approx(1.9)
    assert executar_comando_opc("limite", 13, cliente=fake)[0] == "Meta alterada"
    assert fake.valores[fake.prefix + "Limite"] == 13
    assert executar_comando_opc("desligar", cliente=fake)[0] == "Esteira desligada"
    assert fake.valores[fake.prefix + "Motor"] is False
    assert executar_comando_opc("zerar", cliente=fake)[0] == "Contador zerado"


def test_meta_atingida_exige_zerar_ou_reajustar(monkeypatch):
    monkeypatch.setenv("OPC_NAMESPACE", "1")
    monkeypatch.setenv("OPC_PROGRAMA", "Program1")
    from processo_opc import executar_comando_opc
    fake = CLPFalso()
    fake.valores[fake.prefix + "Quantidade"] = 10
    with pytest.raises(RuntimeError, match="Meta atingida"):
        executar_comando_opc("ligar", cliente=fake)
    assert fake.escritas == []  # falha não envia comando de partida
    executar_comando_opc("zerar", cliente=fake)
    assert executar_comando_opc("ligar", cliente=fake)[0] == "Esteira ligada"
    # Quando Start ficou TRUE após a parada na meta, deve rearmar com borda nova.
    fake.valores[fake.prefix + "Motor"] = False
    executar_comando_opc("ligar", cliente=fake)
    assert fake.escritas[-2:] == [
        (fake.prefix + "Start", False), (fake.prefix + "Start", True)]


def test_falha_na_confirmacao_nao_gera_sucesso(monkeypatch):
    monkeypatch.setenv("OPC_NAMESPACE", "1")
    monkeypatch.setenv("OPC_PROGRAMA", "Program1")
    from processo_opc import executar_comando_opc
    fake = CLPFalso()
    fake.confirmar = lambda *args, **kwargs: (_ for _ in ()).throw(TimeoutError("sem retorno"))
    with pytest.raises(TimeoutError):
        executar_comando_opc("ligar", cliente=fake)


@pytest.fixture
def banco_tmp(monkeypatch, tmp_path):
    monkeypatch.setenv("DB_MODE", "sqlite")
    monkeypatch.setenv("DATABASE_URL", "sqlite:///" + str(tmp_path / "opc.db"))
    monkeypatch.delenv("ADMIN_INICIAL_USUARIO", raising=False)
    monkeypatch.delenv("ADMIN_INICIAL_SENHA", raising=False)
    from banco_dados import obter_engine, inicializar_banco
    obter_engine.cache_clear()
    inicializar_banco(modo_demo=False)
    yield
    obter_engine().dispose()
    obter_engine.cache_clear()


def test_historico_opc_separado_do_antigo(banco_tmp):
    from banco_dados import registrar_amostra_opc, consultar_medicoes_opc_dataframe, \
                            consultar_medicoes_dataframe, consultar_eventos_dataframe
    estado = {"start": True, "motor_ligado": True, "sensor_ativo": False,
              "velocidade_ms": 1.9, "quantidade": 0, "limite": 2}
    assert registrar_amostra_opc(estado, intervalo_segundos=0)
    estado2 = dict(estado, sensor_ativo=True, quantidade=1)
    assert registrar_amostra_opc(estado2, intervalo_segundos=0)
    estado3 = dict(estado, motor_ligado=False, quantidade=2)
    assert registrar_amostra_opc(estado3, intervalo_segundos=0)
    df = consultar_medicoes_opc_dataframe(inicio=date.today(), fim=date.today())
    assert len(df) == 3
    assert "Velocidade (m/s)" in df.columns
    assert "Temperatura (°C)" not in df.columns
    assert df["Peças detectadas"].iloc[-1] == 2
    assert consultar_medicoes_dataframe().empty
    eventos = consultar_eventos_dataframe()
    assert {"Sensor acionado", "Peças detectadas", "Meta atingida"}.issubset(set(eventos["Evento"]))


def test_amostragem_evita_registros_duplicados(banco_tmp):
    from banco_dados import registrar_amostra_opc, consultar_medicoes_opc_dataframe
    estado = {"start": False, "motor_ligado": False, "sensor_ativo": False,
              "velocidade_ms": 0.5, "quantidade": 0, "limite": 10}
    assert registrar_amostra_opc(estado, intervalo_segundos=5)
    assert not registrar_amostra_opc(estado, intervalo_segundos=5)
    assert len(consultar_medicoes_opc_dataframe()) == 1
