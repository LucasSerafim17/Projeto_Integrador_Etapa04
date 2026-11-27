"""Persistência do supervisório. MySQL do SENAI por padrão; SQLite só offline.

As cinco tabelas usam um prefixo próprio porque o database ``senai`` é coletivo.
A aplicação nunca cria/apaga databases e nunca altera tabelas de outros grupos.
"""
from __future__ import annotations

import os
from datetime import datetime, date, time, timedelta
from functools import lru_cache
import re

import pandas as pd

from sqlalchemy import Boolean, DateTime, Float, Integer, String, Text, create_engine, select, text
from sqlalchemy.engine import URL
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column


PREFIXO = os.getenv("DB_TABLE_PREFIX", "pi_lserafim_")
if not re.fullmatch(r"[a-z][a-z0-9_]{2,29}_", PREFIXO):
    raise ValueError("DB_TABLE_PREFIX inválido: use letras minúsculas, números e '_' final (4-31 caracteres).")


class Base(DeclarativeBase):
    pass


class Usuario(Base):
    __tablename__ = PREFIXO + "usuarios"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    nome: Mapped[str] = mapped_column(String(60), unique=True, nullable=False, index=True)
    senha_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    perfil: Mapped[str] = mapped_column(String(20), nullable=False)
    ativo: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    criado_em: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.now)


class Equipamento(Base):
    __tablename__ = PREFIXO + "equipamentos"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    nome: Mapped[str] = mapped_column(String(80), unique=True, nullable=False)
    setor: Mapped[str] = mapped_column(String(80), nullable=False, default="Linha demonstrativa")


class EventoProcesso(Base):
    __tablename__ = PREFIXO + "eventos_processo"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    data_hora: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.now, index=True)
    equipamento: Mapped[str] = mapped_column(String(80), nullable=False)
    evento: Mapped[str] = mapped_column(String(100), nullable=False)
    usuario: Mapped[str] = mapped_column(String(60), nullable=False)
    nivel: Mapped[str] = mapped_column(String(20), nullable=False, default="INFO")
    detalhes: Mapped[str] = mapped_column(Text, nullable=False, default="")


class Medicao(Base):
    __tablename__ = PREFIXO + "medicoes"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    data_hora: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.now, index=True)
    temperatura: Mapped[float] = mapped_column(Float, nullable=False)
    velocidade: Mapped[int] = mapped_column(Integer, nullable=False)
    motor_ligado: Mapped[bool] = mapped_column(Boolean, nullable=False)
    sensor_ativo: Mapped[bool] = mapped_column(Boolean, nullable=False)
    pecas_produzidas: Mapped[int] = mapped_column(Integer, nullable=False)


class EstadoProcesso(Base):
    __tablename__ = PREFIXO + "estado_processo"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    motor_ligado: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    velocidade: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    temperatura: Mapped[float] = mapped_column(Float, nullable=False, default=28.0)
    sensor_ativo: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    pecas_produzidas: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    ultimo_tick: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)


class MedicaoOPC(Base):
    """Historico real do Open Industry Project (m/s, nao RPM)."""
    __tablename__ = PREFIXO + "medicoes_opc"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    data_hora: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.now, index=True)
    start: Mapped[bool] = mapped_column(Boolean, nullable=False)
    motor_ligado: Mapped[bool] = mapped_column(Boolean, nullable=False)
    sensor_ativo: Mapped[bool] = mapped_column(Boolean, nullable=False)
    velocidade_ms: Mapped[float] = mapped_column(Float, nullable=False)
    quantidade: Mapped[int] = mapped_column(Integer, nullable=False)
    limite: Mapped[int] = mapped_column(Integer, nullable=False)


PERFIS = ("admin", "operador", "engenheiro")


def modo_banco() -> str:
    modo = os.getenv("DB_MODE", "mysql").strip().lower()
    if modo not in ("mysql", "sqlite"):
        raise ValueError("DB_MODE deve ser mysql ou sqlite.")
    return modo


def descricao_banco() -> str:
    if modo_banco() == "sqlite":
        return "SQLite local (offline; NÃO é o MySQL exigido)"
    return f"MySQL {os.getenv('DB_HOST', '10.189.87.231')}:{os.getenv('DB_PORT', '3306')}/{os.getenv('DB_NAME', 'senai')}"


@lru_cache(maxsize=1)
def obter_engine():
    if modo_banco() == "sqlite":
        endereco = os.getenv("DATABASE_URL", "sqlite:///./dados_supervisorio.db")
        if not endereco.startswith("sqlite"):
            raise ValueError("No modo offline, DATABASE_URL precisa ser SQLite.")
        return create_engine(endereco, pool_pre_ping=True,
                             connect_args={"check_same_thread": False})
    # URL.create aceita senhas com @, #, : e outros caracteres sem codificação manual.
    senha = os.getenv("DB_PASSWORD", "")
    if not senha:
        raise RuntimeError("Configure DB_PASSWORD no .env (não inclua a senha no código).")
    url = URL.create(
        drivername="mysql+pymysql",
        username=os.getenv("DB_USER", "mysql"),
        password=senha,
        host=os.getenv("DB_HOST", "10.189.87.231"),
        port=int(os.getenv("DB_PORT", "3306")),
        database=os.getenv("DB_NAME", "senai"),
        query={"charset": "utf8mb4"},
    )
    return create_engine(url, pool_pre_ping=True, pool_recycle=1800,
                         pool_timeout=10, connect_args={"connect_timeout": 7,
                         "read_timeout": 15, "write_timeout": 15})


def testar_conexao() -> dict:
    """Somente consulta; não cria tabelas, não altera registros."""
    with obter_engine().connect() as conexao:
        retorno = conexao.execute(text("SELECT 1")).scalar_one()
        banco = conexao.execute(text("SELECT DATABASE()" if modo_banco() == "mysql"
                                       else "SELECT 'sqlite-local' ")).scalar_one()
    return {"resposta": retorno, "database": banco, "tipo": modo_banco()}


def abrir_sessao() -> Session:
    return Session(obter_engine())


def inicializar_banco(modo_demo: bool = True):
    Base.metadata.create_all(obter_engine())
    with abrir_sessao() as db:
        if db.get(EstadoProcesso, 1) is None:
            db.add(EstadoProcesso(id=1, motor_ligado=False, velocidade=0, temperatura=28.0))
        for nome in ("Motor 01", "Esteira 01", "Sensor 01"):
            if db.scalar(select(Equipamento).where(Equipamento.nome == nome)) is None:
                db.add(Equipamento(nome=nome, setor="Célula de transporte"))
        db.commit()

    # Contas didáticas: somente no modo de demonstração.
    if modo_demo and modo_banco() == "sqlite":
        from autenticacao import criar_hash
        exemplos = (("admin", "admin123", "admin"),
                    ("operador", "operador123", "operador"),
                    ("engenheiro", "engenheiro123", "engenheiro"))
        with abrir_sessao() as db:
            for nome, senha, perfil in exemplos:
                if db.scalar(select(Usuario).where(Usuario.nome == nome)) is None:
                    db.add(Usuario(nome=nome, senha_hash=criar_hash(senha), perfil=perfil, ativo=True))
            db.commit()
    else:
        # Opcional: cria o primeiro administrador sem usar contas de demonstração.
        nome_inicial = os.getenv("ADMIN_INICIAL_USUARIO", "").strip().lower()
        senha_inicial = os.getenv("ADMIN_INICIAL_SENHA", "")
        if nome_inicial and len(senha_inicial) >= 12:
            from autenticacao import criar_hash
            with abrir_sessao() as db:
                usuario = db.scalar(select(Usuario).where(Usuario.nome == nome_inicial))
                if usuario is None:
                    db.add(Usuario(nome=nome_inicial, senha_hash=criar_hash(senha_inicial),
                                   perfil="admin", ativo=True))
                    db.commit()


def procurar_usuario(nome: str) -> dict | None:
    with abrir_sessao() as db:
        obj = db.scalar(select(Usuario).where(Usuario.nome == nome))
        if obj is None:
            return None
        return {"id": obj.id, "nome": obj.nome, "senha_hash": obj.senha_hash,
                "perfil": obj.perfil, "ativo": obj.ativo}


def listar_usuarios() -> list[dict]:
    with abrir_sessao() as db:
        objs = db.scalars(select(Usuario).order_by(Usuario.nome)).all()
        return [{"ID": x.id, "Usuário": x.nome, "Perfil": x.perfil,
                 "Ativo": bool(x.ativo), "Criado em": x.criado_em} for x in objs]


def cadastrar_usuario(nome: str, senha_hash: str, perfil: str) -> tuple[bool, str]:
    nome = nome.strip().lower()
    if not nome or len(nome) > 60 or any(c.isspace() for c in nome):
        return False, "Informe um usuário válido, sem espaços (máximo de 60 caracteres)."
    if perfil not in PERFIS:
        return False, "Perfil inválido."
    with abrir_sessao() as db:
        if db.scalar(select(Usuario).where(Usuario.nome == nome)) is not None:
            return False, "Este nome de usuário já existe."
        db.add(Usuario(nome=nome, senha_hash=senha_hash, perfil=perfil, ativo=True))
        db.commit()
    return True, "Usuário cadastrado com sucesso."


def editar_usuario(nome: str, perfil: str, ativo: bool, novo_hash: str | None, executor: str) -> tuple[bool, str]:
    if perfil not in PERFIS:
        return False, "Perfil inválido."
    with abrir_sessao() as db:
        obj = db.scalar(select(Usuario).where(Usuario.nome == nome))
        if obj is None:
            return False, "Usuário não localizado."
        if nome == executor and (not ativo or perfil != "admin"):
            return False, "Não é permitido desativar sua própria conta ou remover seu perfil de administrador."
        if obj.perfil == "admin" and (not ativo or perfil != "admin"):
            admins = db.scalars(select(Usuario).where(Usuario.perfil == "admin", Usuario.ativo.is_(True))).all()
            if len(admins) < 2:
                return False, "Deve permanecer pelo menos um administrador ativo."
        obj.perfil, obj.ativo = perfil, bool(ativo)
        if novo_hash is not None:
            obj.senha_hash = novo_hash
        db.commit()
    return True, "Cadastro atualizado."


def registrar_evento(equipamento: str, evento: str, usuario: str,
                     nivel: str = "INFO", detalhes: str = "", db: Session | None = None):
    item = EventoProcesso(equipamento=equipamento, evento=evento,
                          usuario=usuario or "sistema", nivel=nivel,
                          detalhes=detalhes)
    if db is not None:
        db.add(item)
    else:
        with abrir_sessao() as sessao:
            sessao.add(item)
            sessao.commit()


def listar_eventos(limite: int = 2000) -> list[dict]:
    with abrir_sessao() as db:
        objs = db.scalars(select(EventoProcesso).order_by(EventoProcesso.data_hora.desc(), EventoProcesso.id.desc()).limit(limite)).all()
        return [{"Data/Hora": x.data_hora, "Equipamento": x.equipamento,
                 "Evento": x.evento, "Usuário": x.usuario, "Nível": x.nivel,
                 "Detalhes": x.detalhes} for x in objs]


def listar_medicoes(limite: int = 2000) -> list[dict]:
    with abrir_sessao() as db:
        objs = db.scalars(select(Medicao).order_by(Medicao.data_hora.desc(), Medicao.id.desc()).limit(limite)).all()
        return [{"Data/Hora": x.data_hora, "Temperatura (°C)": round(x.temperatura, 2),
                 "Velocidade (RPM)": x.velocidade, "Motor ligado": bool(x.motor_ligado),
                 "Sensor ativo": bool(x.sensor_ativo), "Peças produzidas": x.pecas_produzidas} for x in reversed(objs)]


def ler_estado() -> dict:
    with abrir_sessao() as db:
        obj = db.get(EstadoProcesso, 1)
        if obj is None:
            raise RuntimeError("Banco não inicializado. Execute inicializar_banco().")
        return {"motor_ligado": bool(obj.motor_ligado), "velocidade": obj.velocidade,
                "temperatura": obj.temperatura, "sensor_ativo": bool(obj.sensor_ativo),
                "pecas_produzidas": obj.pecas_produzidas, "ultimo_tick": obj.ultimo_tick}


# ------------------------------------------------------------
# Consultas exigidas no Tópico 7: SQL -> Pandas DataFrame -> Streamlit
# ------------------------------------------------------------
def _consultar_dataframe(sql: str, parametros: dict | None = None) -> pd.DataFrame:
    with obter_engine().connect() as conexao:
        return pd.read_sql(text(sql), con=conexao, params=parametros or {})


def resumo_eventos() -> tuple[date | None, date | None]:
    tabela = EventoProcesso.__tablename__  # nome validado, não vem de entrada do usuário
    df = _consultar_dataframe(f"SELECT MIN(data_hora) AS inicio, MAX(data_hora) AS fim FROM `{tabela}`")
    if df.empty or pd.isna(df.iloc[0]["inicio"]):
        return None, None
    return pd.Timestamp(df.iloc[0]["inicio"]).date(), pd.Timestamp(df.iloc[0]["fim"]).date()


def opcoes_filtro_eventos() -> dict[str, list[str]]:
    tabela = EventoProcesso.__tablename__
    filtros = {}
    for coluna, chave in [("equipamento", "Equipamento"), ("evento", "Evento"), ("usuario", "Usuário")]:
        df = _consultar_dataframe(f"SELECT DISTINCT `{coluna}` AS valor FROM `{tabela}` ORDER BY `{coluna}`")
        filtros[chave] = [str(v) for v in df["valor"].dropna().tolist()]
    return filtros


def consultar_eventos_dataframe(*, inicio: date | None = None, fim: date | None = None,
                                 equipamento: str | None = None, evento: str | None = None,
                                 usuario: str | None = None, limite: int = 10000) -> pd.DataFrame:
    """Consulta parametrizada diretamente no servidor, inclusive filtros por período."""
    tabela = EventoProcesso.__tablename__
    filtros, parametros = [], {}
    if inicio is not None:
        filtros.append("data_hora >= :inicio")
        parametros["inicio"] = datetime.combine(inicio, time.min)
    if fim is not None:
        filtros.append("data_hora < :fim_exclusivo")
        parametros["fim_exclusivo"] = datetime.combine(fim + timedelta(days=1), time.min)
    for nome, valor in (("equipamento", equipamento), ("evento", evento), ("usuario", usuario)):
        if valor and valor != "Todos":
            filtros.append(f"`{nome}` = :{nome}")
            parametros[nome] = valor
    where = " WHERE " + " AND ".join(filtros) if filtros else ""
    parametros["limite"] = max(1, min(int(limite), 100000))
    sql = (f"SELECT data_hora AS `Data/Hora`, equipamento AS `Equipamento`, "
           f"evento AS `Evento`, usuario AS `Usuário`, nivel AS `Nível`, "
           f"detalhes AS `Detalhes` FROM `{tabela}`{where} "
           "ORDER BY data_hora DESC, id DESC LIMIT :limite")
    df = _consultar_dataframe(sql, parametros)
    if not df.empty:
        df["Data/Hora"] = pd.to_datetime(df["Data/Hora"])
    return df


def consultar_medicoes_dataframe(*, inicio: date | None = None, fim: date | None = None,
                                  limite: int = 10000) -> pd.DataFrame:
    tabela = Medicao.__tablename__
    filtros, params = [], {}
    if inicio is not None:
        filtros.append("data_hora >= :inicio")
        params["inicio"] = datetime.combine(inicio, time.min)
    if fim is not None:
        filtros.append("data_hora < :fim_exclusivo")
        params["fim_exclusivo"] = datetime.combine(fim + timedelta(days=1), time.min)
    where = " WHERE " + " AND ".join(filtros) if filtros else ""
    params["limite"] = max(1, min(int(limite), 100000))
    df = _consultar_dataframe(
        f"SELECT data_hora AS `Data/Hora`, temperatura AS `Temperatura (°C)`, "
        f"velocidade AS `Velocidade (RPM)`, motor_ligado AS `Motor ligado`, "
        f"sensor_ativo AS `Sensor ativo`, pecas_produzidas AS `Peças produzidas` "
        f"FROM `{tabela}`{where} ORDER BY data_hora DESC, id DESC LIMIT :limite", params)
    if not df.empty:
        df["Data/Hora"] = pd.to_datetime(df["Data/Hora"])
        df = df.sort_values("Data/Hora", kind="stable").reset_index(drop=True)
    return df


# ------------------------------------------------------------
# Medicoes do Open Industry Project em tabela propria. A estrutura
# anterior com temperatura/RPM permanece intacta para testes offline.
# ------------------------------------------------------------
def registrar_amostra_opc(estado: dict, intervalo_segundos: int = 5) -> bool:
    """Persiste uma leitura validada do CLP; evita duplicar leituras frequentes.

    A captura ocorre quando a tela esta aberta, nao em um servico de background.
    Contagens baseiam-se no contador do CLP e nao em deteccoes aleatorias.
    """
    agora = datetime.now()
    with abrir_sessao() as db:
        ultima = db.scalar(select(MedicaoOPC).order_by(MedicaoOPC.data_hora.desc(), MedicaoOPC.id.desc()).limit(1))
        if ultima and (agora - ultima.data_hora).total_seconds() < intervalo_segundos:
            return False
        atual = MedicaoOPC(
            data_hora=agora, start=bool(estado["start"]),
            motor_ligado=bool(estado["motor_ligado"]), sensor_ativo=bool(estado["sensor_ativo"]),
            velocidade_ms=float(estado["velocidade_ms"]), quantidade=int(estado["quantidade"]),
            limite=int(estado["limite"]),
        )
        if ultima is not None:
            if not ultima.sensor_ativo and atual.sensor_ativo:
                registrar_evento("Sensor 01", "Sensor acionado", "CLP", detalhes="Presenca detectada por OPC UA", db=db)
            if atual.quantidade > ultima.quantidade:
                registrar_evento(
                    "Esteira 01", "Peças detectadas", "CLP",
                    detalhes=f"Contador: {ultima.quantidade} -> {atual.quantidade} (+{atual.quantidade - ultima.quantidade})", db=db)
            if (ultima.motor_ligado and not atual.motor_ligado and atual.start
                    and atual.limite > 0 and atual.quantidade >= atual.limite):
                registrar_evento("Esteira 01", "Meta atingida", "CLP",
                                 detalhes=f"Esteira parada pelo CLP: {atual.quantidade}/{atual.limite} peças", db=db)
        db.add(atual)
        db.commit()
    return True


def consultar_medicoes_opc_dataframe(*, inicio: date | None = None, fim: date | None = None,
                                       limite: int = 10000) -> pd.DataFrame:
    """SQL -> Pandas: historico de sinais OPC UA (unidade em m/s)."""
    tabela = MedicaoOPC.__tablename__
    filtros, params = [], {}
    if inicio is not None:
        filtros.append("data_hora >= :inicio")
        params["inicio"] = datetime.combine(inicio, time.min)
    if fim is not None:
        filtros.append("data_hora < :fim_exclusivo")
        params["fim_exclusivo"] = datetime.combine(fim + timedelta(days=1), time.min)
    where = " WHERE " + " AND ".join(filtros) if filtros else ""
    params["limite"] = max(1, min(int(limite), 100000))
    df = _consultar_dataframe(
        f"SELECT data_hora AS `Data/Hora`, velocidade_ms AS `Velocidade (m/s)`, "
        f"quantidade AS `Peças detectadas`, limite AS `Meta de produção`, "
        f"motor_ligado AS `Motor ligado`, sensor_ativo AS `Sensor ativo`, "
        f"start AS `Start` FROM `{tabela}`{where} "
        "ORDER BY data_hora DESC, id DESC LIMIT :limite", params)
    if not df.empty:
        df["Data/Hora"] = pd.to_datetime(df["Data/Hora"])
        df = df.sort_values("Data/Hora", kind="stable").reset_index(drop=True)
    return df
