"""Integração da tela Processos com o Open Industry Project por OPC UA.

Baseado no código de esteira fornecido pelo grupo. As leituras são reais;
não há fallback silencioso para a simulação quando o OPC UA falha.
"""
from __future__ import annotations

import os
from functools import lru_cache
from math import isclose, isfinite
from time import monotonic, sleep


def modo_processo() -> str:
    modo = os.getenv("PROCESSO_MODO", "opc").strip().lower()
    if modo not in {"opc", "simulado"}:
        raise ValueError("PROCESSO_MODO deve ser 'opc' ou 'simulado'.")
    return modo


def configuracao_opc() -> dict:
    namespace = int(os.getenv("OPC_NAMESPACE", "1"))
    programa = os.getenv("OPC_PROGRAMA", "Program1").strip()
    if not programa or not programa.replace("_", "").isalnum() or namespace < 0:
        raise ValueError("OPC_PROGRAMA ou OPC_NAMESPACE inválidos.")
    url = os.getenv("OPC_URL", "opc.tcp://127.0.0.1:4843").strip()
    if not url.startswith("opc.tcp://"):
        raise ValueError("OPC_URL deve começar com 'opc.tcp://'.")
    return {"url": url, "namespace": namespace, "programa": programa}


def tags_opc() -> dict[str, str]:
    cfg = configuracao_opc()
    prefixo = f'ns={cfg["namespace"]};s={cfg["programa"]}.'
    return {nome.lower(): prefixo + nome for nome in
            ("Start", "Sensor", "Motor", "Velocidade", "Reset", "Quantidade", "Limite")}


@lru_cache(maxsize=8)
def _criar_cliente(url: str):
    # Carregamento tardio: outras telas continuam acessíveis para diagnóstico,
    # mesmo se o pacote opcua não tiver sido instalado ainda.
    from Classe_OPC import Conexao_Opc
    return Conexao_Opc(url)


def cliente_opc():
    return _criar_cliente(configuracao_opc()["url"])


def ler_variaveis(cliente=None) -> dict:
    cliente = cliente if cliente is not None else cliente_opc()
    tags = tags_opc()
    valores = cliente.leitura_varios(list(tags.values()))
    try:
        for nome in ("start", "sensor", "motor", "reset"):
            if type(valores[tags[nome]]) is not bool:
                raise TypeError(f"{nome} não retornou BOOL")
        quantidade = int(valores[tags["quantidade"]])
        limite = int(valores[tags["limite"]])
        velocidade = float(valores[tags["velocidade"]])
        if not isfinite(velocidade):
            raise ValueError("Velocidade inválida do CLP")
        return {
            "start": valores[tags["start"]],
            "sensor_ativo": valores[tags["sensor"]],
            "motor_ligado": valores[tags["motor"]],
            "reset": valores[tags["reset"]],
            "velocidade_ms": velocidade,
            "quantidade": quantidade,
            "limite": limite,
        }
    except (KeyError, ValueError, TypeError) as erro:
        raise RuntimeError(f"Resposta OPC UA inválida: {erro}") from erro


def _escrever(metodo, tag: str, valor):
    if not metodo(tag, valor):
        raise RuntimeError(f"O CLP recusou a escrita em {tag}")


def _confirmar_valor(cliente, tag: str, esperado, *, timeout=4.0):
    """Confirma uma escrita REAL tolerando arredondamento IEEE-754 do CLP."""
    fim = monotonic() + timeout
    while True:
        atual = cliente.leitura_varios([tag])[tag]
        if (isclose(float(atual), float(esperado), rel_tol=1e-5, abs_tol=1e-5)
                if isinstance(esperado, float) else atual == esperado):
            return atual
        if monotonic() >= fim:
            raise TimeoutError(f"O CLP não confirmou {tag}. Esperado: {esperado}; recebido: {atual}")
        sleep(0.1)


def executar_comando_opc(acao: str, valor=None, cliente=None) -> tuple[str, str, str]:
    """Envia um comando e confirma o estado. Retorna evento, detalhes, equipamento.

    Erros são propagados; a interface NÃO deve anunciar sucesso após timeout.
    """
    cliente = cliente if cliente is not None else cliente_opc()
    t = tags_opc()
    if acao == "ligar":
        estado = ler_variaveis(cliente)
        if estado["reset"]:
            raise RuntimeError("Reset ativo. Aguarde a liberação antes de ligar.")
        if estado["limite"] < 1 or estado["quantidade"] >= estado["limite"]:
            raise RuntimeError("Meta atingida/inválida. Zere o contador ou ajuste o limite.")
        if estado["start"] and estado["motor_ligado"]:
            raise RuntimeError("A esteira já está ligada.")
        if estado["start"] and not estado["motor_ligado"]:
            # O CLP exige nova borda de subida em Start para rearmar.
            _escrever(cliente.escrita_bool, t["start"], False)
            cliente.confirmar({t["start"]: False, t["motor"]: False})
        _escrever(cliente.escrita_bool, t["start"], True)
        cliente.confirmar({t["start"]: True, t["motor"]: True})
        return "Esteira ligada", "Partida confirmada pelo CLP via OPC UA", "Esteira 01"

    if acao == "desligar":
        _escrever(cliente.escrita_bool, t["start"], False)
        cliente.confirmar({t["start"]: False, t["motor"]: False})
        return "Esteira desligada", "Parada confirmada pelo CLP via OPC UA", "Esteira 01"

    if acao == "zerar":
        if not cliente.pulso_bool(t["reset"], duracao=0.25):
            raise RuntimeError("O CLP recusou o pulso de Reset.")
        cliente.confirmar({t["reset"]: False})
        return "Contador zerado", "Pulso de Reset concluído; confira Quantidade no CLP", "Esteira 01"

    if acao == "limite":
        if type(valor) is not int or not 1 <= valor <= 32767:
            raise ValueError("A meta deve ser um número inteiro entre 1 e 32767.")
        _escrever(cliente.escrita_int, t["limite"], valor)
        _confirmar_valor(cliente, t["limite"], valor)
        return "Meta alterada", f"Novo limite confirmado: {valor} peças", "Esteira 01"

    if acao == "velocidade":
        maximo = float(os.getenv("OPC_VELOCIDADE_MAX_MS", "10.0"))
        if type(valor) not in (float, int) or not isfinite(valor) or not 0 <= valor <= maximo:
            raise ValueError(f"A velocidade deve estar entre 0 e {maximo:g} m/s.")
        _escrever(cliente.escrita_float, t["velocidade"], float(valor))
        _confirmar_valor(cliente, t["velocidade"], float(valor))
        return "Velocidade alterada", f"Velocidade confirmada: {float(valor):.2f} m/s", "Esteira 01"

    raise ValueError(f"Comando OPC UA desconhecido: {acao}")


def diagnosticar(cliente=None) -> list[dict]:
    """Diagnóstico somente leitura para ambos os prefixos Main e Program1."""
    cliente = cliente if cliente is not None else cliente_opc()
    t = tags_opc()
    cfg = configuracao_opc()
    alternativa = "Main" if cfg["programa"] != "Main" else "Program1"
    alternativos = [f'ns={cfg["namespace"]};s={alternativa}.{nome.title()}'
                    for nome in t]
    return cliente.diagnostico(list(dict.fromkeys(list(t.values()) + alternativos)))
