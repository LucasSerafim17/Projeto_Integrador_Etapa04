"""Testa o mesmo caminho de envio usado por login/logout no Streamlit."""
from pathlib import Path
from dotenv import load_dotenv
from classe_gerenciador import (GerenciadorLog, cloudwatch_ativo,
                                _regiao_aws, _grupo_aws, _fluxo_aws)

PASTA = Path(__file__).resolve().parent
load_dotenv(dotenv_path=PASTA / ".env")


def main():
    print(f"Destino: {_grupo_aws()} / {_fluxo_aws()} ({_regiao_aws()})")
    if not cloudwatch_ativo():
        print("CloudWatch desabilitado: defina CLOUDWATCH_ATIVO=1 no .env.")
        return 1
    log = GerenciadorLog(str(PASTA / "sistema.log"))
    ok = log.registrar("INFO", "Teste integrado CloudWatch - Projeto Integrador", "teste_cloudwatch")
    if not ok:
        print("Envio não confirmado. Confira o terminal e o arquivo sistema.log.")
        return 1
    print("Evento aceito pela API do CloudWatch (HTTP 200, sem rejeição informada).")
    print("Confirme o registro no console AWS e depois teste login e logout no Streamlit.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
