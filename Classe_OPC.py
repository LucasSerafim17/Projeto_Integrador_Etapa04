from contextlib import contextmanager
from time import monotonic, sleep
from opcua import Client, ua


class Conexao_Opc:
    def __init__(self, url):
        self.url = url

    @contextmanager
    def sessao(self):
        client = Client(self.url, timeout=3)
        client.connect()
        try:
            yield SessaoOPC(client)
        finally:
            client.disconnect()


class SessaoOPC:
    def __init__(self, client):
        self.client = client
        self._lista = None
        self._tags = {}

    def descobrir(self):
        """Percorre Objects sem entrar na arvore padrao Server."""
        if self._lista is not None:
            return self._lista
        vistos = set()
        encontrados = []
        fila = [(self.client.get_objects_node(), ())]
        while fila:
            no, caminho = fila.pop()
            chave = no.nodeid.to_string()
            if chave in vistos:
                continue
            vistos.add(chave)
            if len(vistos) > 5000:
                raise RuntimeError('Limite de exploracao OPC UA atingido.')
            for filho in no.get_children_descriptions():
                if filho.NodeId.NamespaceIndex == 0 and filho.NodeId.Identifier == 2253:
                    continue
                nome = filho.BrowseName.Name
                novo = caminho + (nome,)
                obj = self.client.get_node(filho.NodeId)
                if filho.NodeClass == ua.NodeClass.Variable:
                    encontrados.append((obj, novo, nome))
                elif filho.NodeClass == ua.NodeClass.Object:
                    fila.append((obj, novo))
        self._lista = encontrados
        return encontrados

    def tag(self, nome):
        if nome in self._tags:
            return self._tags[nome]
        alvo = ('Main.' + nome).casefold()
        bare = nome.casefold()
        exatos, simples = [], []
        for no, caminho, browse in self.descobrir():
            ident = str(no.nodeid.Identifier).casefold()
            caminho = tuple(p.casefold() for p in caminho)
            if ident == alvo or (len(caminho) >= 2 and caminho[-2:] == ('main', bare)):
                exatos.append(no)
            elif ident == bare or (browse.casefold() == bare and len(caminho) >= 2 and caminho[-2] == 'main'):
                simples.append(no)
        candidatos = exatos or simples
        unicos = {n.nodeid.to_string(): n for n in candidatos}
        if len(unicos) != 1:
            motivo = 'nao publicada' if not unicos else 'ambigua: ' + ', '.join(unicos)
            raise RuntimeError(f'Tag {nome}: {motivo}. Consulte Diagnostico OPC UA.')
        no = next(iter(unicos.values()))
        self._tags[nome] = no
        return no

    def ler(self, nome):
        no = self.tag(nome)
        try:
            return no.get_value()
        except Exception as exc:
            raise RuntimeError(f'Leitura {nome} [{no.nodeid.to_string()}]: {exc}') from exc

    def escrever(self, nome, valor, tipo):
        no = self.tag(nome)
        try:
            if ua.AccessLevel.CurrentWrite not in no.get_user_access_level():
                raise RuntimeError('sem permissao de escrita; confira as conexoes da cena')
            dados = ua.DataValue(ua.Variant(valor, tipo))
            dados.StatusCode = None
            dados.SourceTimestamp = None
            dados.ServerTimestamp = None
            no.set_attribute(ua.AttributeIds.Value, dados)
        except Exception as exc:
            raise RuntimeError(f'Escrita {nome} [{no.nodeid.to_string()}]: {exc}') from exc

    def bool(self, nome, valor):
        self.escrever(nome, valor, ua.VariantType.Boolean)

    def confirmar(self, esperados, timeout=4):
        fim = monotonic() + timeout
        while True:
            atuais = {nome: self.ler(nome) for nome in esperados}
            if atuais == esperados:
                return
            if monotonic() >= fim:
                raise TimeoutError(f'Esperado {esperados}; recebido {atuais}.')
            sleep(0.1)

    def diagnostico(self):
        linhas = []
        for no, caminho, nome in self.descobrir():
            linha = {'Variavel': nome, 'Caminho': '/'.join(caminho), 'NodeId': no.nodeid.to_string()}
            try:
                linha['Valor'] = str(no.get_value())
            except Exception as exc:
                linha['Valor'] = str(exc)
            try:
                linha['Escrita'] = 'Sim' if ua.AccessLevel.CurrentWrite in no.get_user_access_level() else 'Nao'
            except Exception as exc:
                linha['Escrita'] = str(exc)
            linhas.append(linha)
        return linhas
