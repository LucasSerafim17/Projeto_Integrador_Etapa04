"""Diagnostico OPC UA SOMENTE LEITURA: nao liga, nao para nem altera o CLP."""
import sys
from pathlib import Path
from dotenv import load_dotenv

load_dotenv(dotenv_path=Path(__file__).with_name(".env"))

from processo_opc import configuracao_opc, ler_variaveis, diagnosticar


def main():
    cfg = configuracao_opc()
    print("Servidor OPC UA:", cfg["url"])
    print("Programa:", cfg["programa"], "| Namespace:", cfg["namespace"])
    try:
        estado = ler_variaveis()
        print("Leitura bem-sucedida:")
        for chave, valor in estado.items():
            print(f"  {chave}: {valor}")
        return 0
    except Exception as erro:
        print(f"Leitura não confirmada: {type(erro).__name__}: {erro}")
        print("Diagnóstico de tags (somente leitura):")
        try:
            for linha in diagnosticar():
                print(linha)
        except Exception as diag:
            print(f"Diagnóstico indisponível: {diag}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
