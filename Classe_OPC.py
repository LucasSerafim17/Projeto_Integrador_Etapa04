from math import isfinite
from time import monotonic, sleep
from opcua import Client, ua


class Conexao_Opc:
    def __init__(self, url):
        self.url = url

    # Validacao dos NodeIds do Open Industry Project.
    def __validar(self, node):
        return (
            isinstance(node, str)
            and node.startswith("ns=")
            and ";s=" in node
        )

    def __conectar(self):
        cliente = Client(self.url, timeout=3)
        cliente.connect()
        return cliente

    def __obter_node(self, cliente, node):
        return cliente.get_node(node)

    def leitura_valor(self, node):
        if not self.__validar(node):
            return None
        return self.leitura_varios([node])[node]

    # Uma conexao por conjunto de leituras, em vez de uma por tag.
    def leitura_varios(self, nodes):
        nodes = list(nodes)
        if not nodes or not all(self.__validar(n) for n in nodes):
            raise ValueError("NodeId OPC UA invalido.")
        cliente = self.__conectar()
        try:
            objetos = [self.__obter_node(cliente, n) for n in nodes]
            resultados = cliente.uaclient.get_attributes(
                [no.nodeid for no in objetos], ua.AttributeIds.Value
            )
            valores = []
            for tag, resultado in zip(nodes, resultados):
                try:
                    resultado.StatusCode.check()
                except Exception as erro:
                    raise RuntimeError(f"Falha ao ler {tag}: {erro}") from erro
                valores.append(resultado.Value.Value)
            return dict(zip(nodes, valores))
        finally:
            cliente.disconnect()

    def __escrever(self, node, valor, tipo):
        if not self.__validar(node):
            return False
        cliente = self.__conectar()
        try:
            no = self.__obter_node(cliente, node)
            dados = ua.DataValue(ua.Variant(valor, tipo))
            dados.StatusCode = None
            dados.SourceTimestamp = None
            dados.ServerTimestamp = None
            try:
                no.set_attribute(ua.AttributeIds.Value, dados)
            except Exception as erro:
                raise RuntimeError(f"Falha ao escrever {node}: {erro}") from erro
            return True
        finally:
            cliente.disconnect()

    # BOOL do CLP -> Boolean no OPC UA.
    def escrita_bool(self, node, valor):
        if type(valor) is not bool:
            return False
        return self.__escrever(node, valor, ua.VariantType.Boolean)

    def pulso_bool(self, node, duracao=0.25):
        """Envia TRUE e libera em FALSE na mesma conexão OPC UA."""
        if not self.__validar(node) or not isfinite(duracao) or duracao <= 0:
            return False
        cliente = self.__conectar()
        try:
            no = cliente.get_node(node)

            def escrever_bool(valor):
                dados = ua.DataValue(ua.Variant(valor, ua.VariantType.Boolean))
                dados.StatusCode = None
                dados.SourceTimestamp = None
                dados.ServerTimestamp = None
                no.set_attribute(ua.AttributeIds.Value, dados)

            # Garante uma borda nova caso o comando anterior tenha ficado ativo.
            if no.get_value():
                escrever_bool(False)
                sleep(duracao)
            try:
                escrever_bool(True)
                sleep(duracao)
            finally:
                # Tenta liberar mesmo se ocorrer uma falha durante o pulso.
                escrever_bool(False)
            return True
        except Exception as erro:
            raise RuntimeError(f"Falha no pulso {node}: {erro}. Verifique se a tag voltou a FALSE.") from erro
        finally:
            cliente.disconnect()

    # REAL do CLP -> Float no OPC UA.
    def escrita_float(self, node, valor):
        if type(valor) not in (int, float):
            return False
        if not isfinite(valor) or abs(valor) > 3.4028234663852886e38:
            return False
        return self.__escrever(node, float(valor), ua.VariantType.Float)

    # INT do CLP -> Int16 no OPC UA.
    def escrita_int(self, node, valor):
        if type(valor) is not int or not -32768 <= valor <= 32767:
            return False
        return self.__escrever(node, valor, ua.VariantType.Int16)

    def confirmar(self, esperados, timeout=4.0):
        """Aguarda o retorno do CLP; não confunde escrita aceita com execução."""
        cliente = self.__conectar()
        try:
            nos = {tag: cliente.get_node(tag) for tag in esperados}
            fim = monotonic() + timeout
            while True:
                atuais = {tag: no.get_value() for tag, no in nos.items()}
                if all(atuais[tag] == valor for tag, valor in esperados.items()):
                    return atuais
                if monotonic() >= fim:
                    raise TimeoutError(f"CLP não confirmou. Esperado: {esperados}; recebido: {atuais}")
                sleep(0.1)
        finally:
            cliente.disconnect()

    def diagnostico(self, nodes):
        cliente = self.__conectar()
        try:
            resultado = []
            for tag in nodes:
                no = cliente.get_node(tag)
                try:
                    valor = no.get_value()
                    escrita = ua.AccessLevel.CurrentWrite in no.get_user_access_level()
                    resultado.append({"Tag": tag, "Valor": str(valor), "Escrita permitida": escrita})
                except Exception as erro:
                    resultado.append({"Tag": tag, "Valor": str(erro), "Escrita permitida": "?"})
            return resultado
        finally:
            cliente.disconnect()
