"""Seis telas da Etapa 04, ampliando o exemplo 'telas.py' das aulas."""
from __future__ import annotations

import os
from datetime import datetime, timedelta

import pandas as pd
import streamlit as st

from autenticacao import autenticar, criar_hash, tem_permissao
from banco_dados import (cadastrar_usuario, editar_usuario, ler_estado,
                         listar_medicoes, listar_usuarios, consultar_eventos_dataframe,
                         consultar_medicoes_dataframe, resumo_eventos, opcoes_filtro_eventos,
                         descricao_banco, registrar_evento, registrar_amostra_opc,
                         consultar_medicoes_opc_dataframe)
from classe_gerenciador import ler_logs_cloudwatch, ler_logs_local
from simulador import atualizar_simulacao, executar_comando
from processo_opc import (modo_processo, ler_variaveis, executar_comando_opc,
                          diagnosticar, configuracao_opc)


# ==============================================================
# TELA 01 — LOGIN
# ==============================================================
def tela_login(log, modo_demo: bool):
    st.title("🔐 Sistema Supervisório Industrial")
    st.caption("Projeto Integrador | Engenharia de Controle e Automação | SENAI")
    st.subheader("Autenticação")

    with st.form("form_login", clear_on_submit=False):
        usuario = st.text_input("Usuário", placeholder="Digite seu usuário")
        senha = st.text_input("Senha", type="password", placeholder="Digite sua senha")
        entrar = st.form_submit_button("Entrar", use_container_width=True)

    if entrar:
        if autenticar(usuario, senha, log):
            st.rerun()
        st.error("Usuário ou senha inválidos, ou conta desativada.")

    if modo_demo:
        st.divider()
        st.info("**Ambiente demonstrativo:** as contas abaixo são apenas para testes locais. "
                "Não publique a aplicação com o modo de demonstração ativo.")
        st.code("admin / admin123\noperador / operador123\nengenheiro / engenheiro123", language="text")


# ==============================================================
# TELA 02 — PROCESSOS
# ==============================================================
def _desenho_esteira(estado: dict, *, origem: str = "simulado"):
    """Desenho ilustrativo. O estado/sensor vem do OPC UA quando origem=opc."""
    velocidade_lida = float(estado["velocidade"])
    ligado = bool(estado["motor_ligado"] and velocidade_lida > 0)
    ativo = "ligado" if ligado else "parado"
    velocidade = (max(0.4, 2.5 - velocidade_lida / 5.0) if origem == "opc"
                  else max(0.4, 2.5 - velocidade_lida / 1100)) if ligado else 0
    unidade = "m/s" if origem == "opc" else "RPM"
    valor_velocidade = f"{velocidade_lida:.2f}" if origem == "opc" else str(int(velocidade_lida))
    titulo = "OPEN INDUSTRY PROJECT — SINAIS OPC UA" if origem == "opc" else "CÉLULA DE TRANSPORTE — DEMONSTRAÇÃO"
    sensor_cor = "#efb934" if estado["sensor_ativo"] else "#64748b"
    estado_texto = "EM OPERAÇÃO" if ligado else "PARADA"
    html = f"""
    <style>
      .planta {{font-family:Arial,sans-serif;background:#111e2a;color:#e5edf7;
               border-radius:14px;padding:22px;overflow:hidden;}}
      .planta .cab {{display:flex;justify-content:space-between;align-items:center;gap:12px;
                   font-size:14px;margin-bottom:20px}}
      .planta .status {{background:{'#126b52' if ligado else '#4b5563'};
                      padding:6px 12px;border-radius:16px;font-weight:700;font-size:12px;}}
      .linha {{position:relative;display:flex;align-items:center;height:120px;}}
      .motor {{width:82px;z-index:2;background:#0e74ae;border:2px solid #6ac9f7;
               border-radius:12px;padding:16px 4px;text-align:center;font-weight:700;font-size:12px;}}
      .esteira {{flex:1;height:65px;position:relative;overflow:hidden;
                border:5px solid #8494a7;border-radius:8px;
                background:repeating-linear-gradient(90deg,#283f54 0px,#283f54 27px,#34546b 27px,#34546b 34px);}}
      .esteira.ligado:after {{content:'';position:absolute;inset:0;background:repeating-linear-gradient(90deg,
                   transparent 0px,transparent 32px,#b5d3e22b 32px,#b5d3e22b 42px);
                   animation:mov {velocidade:.2f}s linear infinite;}}
      .caixa {{position:absolute;z-index:1;left:38%;top:7px;width:43px;height:43px;
               border:3px solid #dfaf68;background:#b57d3b;border-radius:4px;
               {'animation:peca 6s linear infinite;' if ligado else ''}}}
      .sensor {{width:60px;text-align:center;z-index:2;font-size:12px;}}
      .sensor .ponto {{width:17px;height:17px;border-radius:100%;background:{sensor_cor};margin:8px auto;
                       box-shadow:0 0 12px {sensor_cor};}}
      .rodape {{display:flex;flex-wrap:wrap;gap:12px;margin-top:12px;font-size:12px;color:#c1d3e1;}}
      @keyframes mov {{from {{transform:translateX(0)}} to {{transform:translateX(-42px)}}}}
      @keyframes peca {{0% {{left:-50px}} 100% {{left:calc(100% + 5px)}}}}
    </style>
    <div class="planta" aria-label="Representação ilustrativa da esteira e do motor">
      <div class="cab"><strong>{titulo}</strong>
        <span class="status">{estado_texto}</span></div>
      <div class="linha">
        <div class="motor">⚙<div>MOTOR 01</div></div>
        <div class="esteira {ativo}"><div class="caixa"></div></div>
        <div class="sensor">SENSOR 01<div class="ponto"></div></div>
      </div>
      <div class="rodape"><span>Motor: {'LIGADO' if estado['motor_ligado'] else 'DESLIGADO'}</span>
      <span>Velocidade: {valor_velocidade} {unidade}</span>
      <span>Peças: {estado['pecas_produzidas']}</span></div>
    </div>
    """
    st.html(html)


@st.fragment(run_every=3)
def monitorar_processo():
    """Atualiza as informações simuladas sem redesenhar toda a aplicação."""
    estado = atualizar_simulacao()
    a, b, c, d = st.columns(4)
    a.metric("Temperatura", f"{estado['temperatura']:.1f} °C")
    b.metric("Velocidade", f"{estado['velocidade']} RPM")
    c.metric("Peças produzidas", estado["pecas_produzidas"])
    d.metric("Sensor 01", "ACIONADO" if estado["sensor_ativo"] else "LIVRE")
    _desenho_esteira(estado)
    if estado["temperatura"] >= 65:
        st.error("🚨 Temperatura acima do limite demonstrativo de 65 °C.")
    elif not estado["motor_ligado"]:
        st.info("Motor desligado. A esteira está parada.")
    else:
        st.success("Processo operando no modo de demonstração.")

    dados = consultar_medicoes_dataframe(limite=30)
    if not dados.empty:
        st.subheader("Histórico recente de temperatura")
        st.line_chart(dados, x="Data/Hora", y="Temperatura (°C)")


def tela_processo_simulado(log):
    st.title("⚙️ Controle do Processo")
    st.caption("Simulação local de uma célula de transporte de peças | Atualização automática a cada 3 segundos")
    st.warning("**Modo simulado opcional:** motor, temperatura e sensor são gerados em Python, "
               "sem CLP. Para usar o Open Industry Project, configure PROCESSO_MODO=opc no .env.")
    atual = ler_estado()
    st.subheader("Motor 01 — comandos de operação")
    c1, c2, c3 = st.columns(3)
    with c1:
        if st.button("🟢 Ligar motor", use_container_width=True, disabled=atual["motor_ligado"]):
            ok, mensagem = executar_comando("ligar", st.session_state.usuario)
            log.registrar("INFO" if ok else "WARNING", mensagem, st.session_state.usuario)
            st.rerun()
    with c2:
        if st.button("🔴 Desligar motor", use_container_width=True, disabled=not atual["motor_ligado"]):
            ok, mensagem = executar_comando("desligar", st.session_state.usuario)
            log.registrar("INFO" if ok else "WARNING", mensagem, st.session_state.usuario)
            st.rerun()
    with c3:
        if st.button("↺ Zerar contador", use_container_width=True):
            ok, mensagem = executar_comando("zerar", st.session_state.usuario)
            log.registrar("INFO" if ok else "WARNING", mensagem, st.session_state.usuario)
            st.rerun()

    with st.form("form_velocidade"):
        velocidade = st.slider("Velocidade do Motor (RPM)", 0, 1800,
                               value=int(atual["velocidade"]), step=100)
        aplicar = st.form_submit_button("Aplicar velocidade")
    if aplicar:
        ok, mensagem = executar_comando("velocidade", st.session_state.usuario, velocidade)
        log.registrar("INFO" if ok else "WARNING", mensagem, st.session_state.usuario)
        (st.success if ok else st.warning)(mensagem)
    st.divider()
    st.subheader("Monitoramento do processo")
    monitorar_processo()


@st.fragment(run_every="1s")
def monitorar_processo_opc():
    """Leitura real a cada 1 s; amostragem MySQL a cada N segundos."""
    try:
        estado = ler_variaveis()
    except Exception as erro:
        st.error(f"CLP OPC UA indisponível: {erro}")
        st.caption("Dados reais não foram recebidos. Nenhum valor fictício será exibido.")
        return

    a, b, c, d = st.columns(4)
    a.metric("Esteira", "Ligada" if estado["motor_ligado"] else "Desligada")
    b.metric("Sensor", "Caixa detectada" if estado["sensor_ativo"] else "Livre")
    c.metric("Velocidade", f'{estado["velocidade_ms"]:.2f} m/s')
    d.metric("Peças detectadas", estado["quantidade"])
    st.metric("Meta de produção", estado["limite"])

    if estado["limite"] > 0:
        progresso = min(1.0, max(0.0, estado["quantidade"] / estado["limite"]))
        st.progress(progresso, text=f'{estado["quantidade"]} / {estado["limite"]} peças')
        if estado["quantidade"] >= estado["limite"]:
            if estado["motor_ligado"]:
                st.warning("Meta atingida, mas o motor ainda está ligado. Verifique a lógica do CLP.")
            else:
                st.success("Meta atingida; esteira parada pelo CLP.")
        elif estado["motor_ligado"]:
            st.info("Produção em andamento.")
        else:
            st.info("Esteira parada. Use Ligar para iniciar/rearmar.")
    else:
        st.error("Limite de produção inválido no CLP.")

    _desenho_esteira({"motor_ligado": estado["motor_ligado"],
                     "velocidade": estado["velocidade_ms"],
                     "sensor_ativo": estado["sensor_ativo"],
                     "pecas_produzidas": estado["quantidade"]}, origem="opc")
    st.caption("Sinais lidos do CLP por OPC UA • Atualização de tela a cada 1 segundo. "
               "A animação é ilustrativa e segue os estados recebidos.")

    try:
        intervalo = max(1, int(os.getenv("OPC_HISTORICO_INTERVALO", "5")))
        registrar_amostra_opc(estado, intervalo_segundos=intervalo)
    except Exception as erro:
        st.warning(f"Leitura OPC UA concluída, porém não foi possível armazenar histórico no MySQL: {erro}")

    with st.expander("Estado das tags (somente leitura)"):
        st.write({"Start": estado["start"], "Reset": estado["reset"],
                  "Motor": estado["motor_ligado"], "Sensor": estado["sensor_ativo"]})


def _executar_acao_opc(log, acao: str, valor=None):
    """Mostra resultado real: comando só recebe sucesso após confirmação do CLP."""
    try:
        evento, detalhes, equipamento = executar_comando_opc(acao, valor)
    except Exception as erro:
        log.registrar("WARNING", f"Comando OPC UA recusado ({acao}): {erro}", st.session_state.usuario)
        st.session_state["opc_feedback"] = ("error", f"Comando não confirmado: {erro}")
    else:
        falha_banco = None
        try:
            registrar_evento(equipamento, evento, st.session_state.usuario, detalhes=detalhes)
        except Exception as erro:
            falha_banco = f"{type(erro).__name__}: {erro}"
        log.registrar("INFO", f"{evento} — {detalhes}", st.session_state.usuario)
        if falha_banco:
            st.session_state["opc_feedback"] = (
                "warning", f"Comando confirmado no CLP, mas o histórico não foi salvo: {falha_banco}")
        else:
            st.session_state["opc_feedback"] = ("success", detalhes)
    st.rerun()


def tela_processo_opc(log):
    """Tela de processo integrada com o projeto principal e com o PLC real."""
    cfg = configuracao_opc()
    st.title("🏭 Supervisório — Esteira")
    st.caption(f'Open Industry Project | {cfg["url"]} | {cfg["programa"]}')
    aviso = st.session_state.pop("opc_feedback", None)
    if aviso:
        tipo, mensagem = aviso
        getattr(st, tipo)(mensagem)

    # Estado real no carregamento da tela; não esconder erro com valores simulados.
    try:
        atual = ler_variaveis()
    except Exception as erro:
        atual = None
        st.error(f"Não foi possível estabelecer comunicação OPC UA: {erro}")
        st.info("Confirme que o Open Industry Project está em execução, OPC UA ativo "
                "e os NodeIds/endpoint configurados no .env estão corretos.")

    c1, c2, c3 = st.columns(3)
    with c1:
        if st.button("▶️ Ligar esteira", use_container_width=True, disabled=atual is None):
            _executar_acao_opc(log, "ligar")
    with c2:
        if st.button("⏹️ Desligar esteira", use_container_width=True, disabled=atual is None):
            _executar_acao_opc(log, "desligar")
    with c3:
        if st.button("🔄 Zerar contador", use_container_width=True, disabled=atual is None):
            _executar_acao_opc(log, "zerar")

    st.divider()
    st.subheader("Configuração de produção")
    c4, c5 = st.columns(2)
    with c4:
        with st.form("opc_form_limite"):
            limite_atual = max(1, min(32767, int(atual["limite"]))) if atual else 10
            limite = st.number_input("Limite de peças", min_value=1, max_value=32767,
                                     value=limite_atual, step=1)
            aplicar = st.form_submit_button("Aplicar limite", disabled=atual is None)
        if aplicar:
            _executar_acao_opc(log, "limite", int(limite))
    with c5:
        with st.form("opc_form_velocidade"):
            maximo = float(os.getenv("OPC_VELOCIDADE_MAX_MS", "10"))
            velocidade_atual = max(0.0, min(maximo, float(atual["velocidade_ms"]))) if atual else 0.5
            velocidade = st.number_input("Velocidade (m/s)", min_value=0.0,
                                         max_value=maximo, value=velocidade_atual,
                                         step=0.1, format="%.2f")
            aplicar_vel = st.form_submit_button("Aplicar velocidade", disabled=atual is None)
        if aplicar_vel:
            _executar_acao_opc(log, "velocidade", float(velocidade))

    st.divider()
    st.subheader("Monitoramento do processo")
    monitorar_processo_opc()

    with st.expander("Diagnóstico OPC UA"):
        st.caption("Consulta de tags em somente leitura. "
                   "O código PLC fornecido declara PROGRAM Main; o app anterior utiliza Program1.")
        if st.button("Verificar acesso às tags"):
            try:
                st.dataframe(pd.DataFrame(diagnosticar()), use_container_width=True, hide_index=True)
            except Exception as erro:
                st.error(f"Falha no diagnóstico: {erro}")


def tela_processo(log):
    """Mesma entrada esperada por app.py, com OPC UA como modo padrão."""
    if modo_processo() == "opc":
        tela_processo_opc(log)
    else:
        tela_processo_simulado(log)


# ==============================================================
# TELA 03 — BANCO DE DADOS
# ==============================================================
def tela_banco_dados():
    st.title("🗃️ Acesso ao Banco de Dados")
    st.caption(f"Consulta SQL executada no servidor | {descricao_banco()} | pd.read_sql → st.dataframe")
    minimo, maximo = resumo_eventos()
    if minimo is None:
        st.info("Nenhum evento encontrado. Execute comandos na tela Processos para gerar o histórico.")
        return
    filtros = opcoes_filtro_eventos()
    col1, col2 = st.columns(2)
    with col1:
        periodo = st.date_input("Período", value=(minimo, maximo),
                                min_value=minimo, max_value=maximo)
    with col2:
        equipamento = st.selectbox("Equipamento", ["Todos"] + filtros["Equipamento"])
    col3, col4 = st.columns(2)
    with col3:
        evento = st.selectbox("Tipo de evento", ["Todos"] + filtros["Evento"])
    with col4:
        usuario = st.selectbox("Usuário", ["Todos"] + filtros["Usuário"])
    limite = st.number_input("Limite máximo de linhas", 100, 100000, 10000, step=1000)
    inicio, fim = (periodo if len(periodo) == 2 else (None, None)) if isinstance(periodo, (tuple, list)) else (periodo, periodo)
    if isinstance(periodo, (tuple, list)) and len(periodo) != 2:
        st.info("Selecione também a data final para aplicar o filtro por período.")
        return
    registros = consultar_eventos_dataframe(inicio=inicio, fim=fim, equipamento=equipamento,
                                           evento=evento, usuario=usuario, limite=int(limite))
    st.metric("Eventos encontrados (até o limite selecionado)", len(registros))
    if len(registros) == limite:
        st.warning("A consulta atingiu o limite selecionado. Aumente o limite ou restrinja os filtros.")
    st.dataframe(registros, use_container_width=True, hide_index=True)
    st.download_button("Baixar CSV dos eventos filtrados",
                       data=registros.to_csv(index=False).encode("utf-8-sig"),
                       file_name="eventos_processo.csv", mime="text/csv")


# ==============================================================
# TELA 04 — GRÁFICOS
# ==============================================================
def tela_graficos():
    st.title("📈 Gráficos e Indicadores")
    modo = modo_processo()
    origem = "Open Industry Project — OPC UA" if modo == "opc" else "Simulação Python (offline)"
    st.caption(f"Histórico no banco de dados | {descricao_banco()} | Origem: {origem}")
    col1, col2 = st.columns(2)
    with col1:
        inicio = st.date_input("Dados a partir de", value=datetime.now().date() - timedelta(days=30), key="graf_ini")
    with col2:
        fim = st.date_input("Até", value=datetime.now().date(), key="graf_fim")
    if inicio > fim:
        st.warning("A data inicial não pode ser posterior à data final.")
        return

    eventos = consultar_eventos_dataframe(inicio=inicio, fim=fim)
    if modo == "opc":
        medidas = consultar_medicoes_opc_dataframe(inicio=inicio, fim=fim)
        if medidas.empty:
            st.info("Ainda não há leituras OPC UA gravadas nesse período. "
                    "Abra a tela Processos com o CLP conectado para coletar dados reais.")
        else:
            c1, c2, c3 = st.columns(3)
            c1.metric("Medições OPC UA", len(medidas))
            c2.metric("Velocidade média", f'{medidas["Velocidade (m/s)"].mean():.2f} m/s')
            c3.metric("Última contagem", int(medidas["Peças detectadas"].iloc[-1]))
            st.subheader("Evolução da esteira")
            metrica = st.selectbox("Variável do CLP", ["Velocidade (m/s)",
                            "Peças detectadas", "Meta de produção"])
            st.line_chart(medidas, x="Data/Hora", y=metrica)
            with st.expander("Tabela de medições OPC UA"):
                st.dataframe(medidas, use_container_width=True, hide_index=True)
        st.caption("Valores do CLP; velocidade em m/s. Não há sensor de temperatura nas tags OPC UA fornecidas.")
    else:
        medidas = consultar_medicoes_dataframe(inicio=inicio, fim=fim)
        if medidas.empty:
            st.info("Ainda não há medições simuladas no período. Abra Processos para gerar leituras locais.")
        else:
            c1, c2, c3 = st.columns(3)
            c1.metric("Medições simuladas", len(medidas))
            c2.metric("Temperatura média", f'{medidas["Temperatura (°C)"].mean():.1f} °C')
            c3.metric("Última contagem de peças", int(medidas["Peças produzidas"].iloc[-1]))
            st.subheader("Evolução do processo demonstrativo")
            metrica = st.selectbox("Variável simulada", ["Temperatura (°C)", "Velocidade (RPM)",
                                                  "Peças produzidas"])
            st.line_chart(medidas, x="Data/Hora", y=metrica)
        st.caption("Dados gerados pelo simulador Python, sem conexão com OPC UA.")

    st.subheader("Eventos registrados por tipo")
    if eventos.empty:
        st.info("Ainda não há eventos operacionais no período.")
    else:
        contagem = eventos.groupby("Evento").size().reset_index(name="Quantidade")
        st.bar_chart(contagem, x="Evento", y="Quantidade")


# ==============================================================
# TELA 05 — CADASTRO DE USUÁRIOS
# ==============================================================
def tela_cadastro_usuarios(log):
    st.title("👥 Cadastro de Usuários")
    if not tem_permissao(st.session_state.perfil, "Cadastro de Usuários"):
        st.error("Acesso não autorizado.")
        log.registrar("WARNING", "Tentativa de acesso não autorizado ao cadastro", st.session_state.usuario)
        st.stop()

    st.subheader("Novo usuário")
    with st.form("form_cadastrar", clear_on_submit=True):
        nome = st.text_input("Nome de usuário", max_chars=60)
        senha = st.text_input("Senha inicial", type="password")
        perfil = st.selectbox("Perfil", ["operador", "engenheiro", "admin"])
        cadastrar = st.form_submit_button("Cadastrar")
    if cadastrar:
        if len(senha) < 8:
            st.error("A senha deve ter pelo menos 8 caracteres.")
        else:
            ok, msg = cadastrar_usuario(nome, criar_hash(senha), perfil)
            (st.success if ok else st.warning)(msg)
            if ok:
                log.registrar("INFO", f"Usuário {nome.strip().lower()} cadastrado com perfil {perfil}", st.session_state.usuario)
                st.rerun()

    st.divider()
    st.subheader("Usuários cadastrados")
    lista = pd.DataFrame(listar_usuarios())
    st.dataframe(lista, use_container_width=True, hide_index=True)
    if lista.empty:
        return

    st.subheader("Editar usuário")
    selecao = st.selectbox("Selecionar usuário", lista["Usuário"].tolist())
    atual = lista.loc[lista["Usuário"] == selecao].iloc[0]
    with st.form("form_editar_usuario"):
        novo_perfil = st.selectbox("Perfil de acesso", ["admin", "operador", "engenheiro"],
                                   index=["admin", "operador", "engenheiro"].index(atual["Perfil"]))
        ativo = st.checkbox("Usuário ativo", value=bool(atual["Ativo"]))
        nova_senha = st.text_input("Nova senha (deixe em branco para manter)", type="password")
        salvar = st.form_submit_button("Salvar alterações")
    if salvar:
        if nova_senha and len(nova_senha) < 8:
            st.error("A nova senha deve conter pelo menos 8 caracteres.")
        else:
            hash_senha = criar_hash(nova_senha) if nova_senha else None
            ok, msg = editar_usuario(selecao, novo_perfil, ativo, hash_senha, st.session_state.usuario)
            (st.success if ok else st.warning)(msg)
            if ok:
                log.registrar("INFO", f"Cadastro de {selecao} atualizado", st.session_state.usuario)
                st.rerun()


# ==============================================================
# TELA 06 — MONITORAMENTO DE SEGURANÇA
# ==============================================================
def tela_monitoramento(log, arquivo):
    st.title("🛡️ Monitoramento de Segurança")
    if not tem_permissao(st.session_state.perfil, "Monitoramento de Segurança"):
        st.error("Acesso não autorizado.")
        log.registrar("WARNING", "Tentativa de acesso não autorizado ao monitoramento", st.session_state.usuario)
        st.stop()

    fontes = ["Arquivo de logs local"]
    if os.getenv("CLOUDWATCH_ATIVO", "0") == "1":
        fontes.append("AWS CloudWatch")
    fonte = st.selectbox("Origem dos logs", fontes)
    try:
        logs = ler_logs_cloudwatch() if fonte == "AWS CloudWatch" else ler_logs_local(arquivo)
    except Exception as erro:
        st.error(f"Não foi possível consultar o CloudWatch: {type(erro).__name__}. Confira as credenciais e permissões AWS.")
        return

    if logs.empty:
        st.info("Nenhum registro de segurança encontrado.")
        return
    logs["data"] = pd.to_datetime(logs["data"], errors="coerce")
    logs = logs.dropna(subset=["data"])
    if logs.empty:
        st.warning("O arquivo de logs não possui datas válidas para análise.")
        return

    st.subheader("Eventos por severidade")
    indicadores = ["INFO", "WARNING", "ERROR", "CRITICAL"]
    cols = st.columns(5)
    cols[0].metric("Total", len(logs))
    for i, tipo in enumerate(indicadores, 1):
        cols[i].metric(tipo, int((logs["nivel"] == tipo).sum()))

    st.divider()
    minutos = st.number_input("Período de análise (minutos)", min_value=1, max_value=10080, value=60, step=5)
    desde = datetime.now() - timedelta(minutes=int(minutos))
    invalidas = logs[
        (logs["data"] >= pd.Timestamp(desde)) &
        logs["mensagem"].astype(str).str.contains("Tentativa de login inválida", case=False, regex=False, na=False)
    ]
    qtd = len(invalidas)
    st.metric("Tentativas inválidas no período", qtd)
    if qtd >= 3:
        st.error("🚨 ALERTA: três ou mais tentativas de login inválidas foram identificadas no período.")
    elif qtd > 0:
        st.warning("Atenção: há tentativas inválidas recentes.")
    else:
        st.success("Nenhuma tentativa inválida foi identificada no período.")
    st.caption("Critério didático: três tentativas inválidas no período. A análise não prova a ocorrência de um ataque.")

    contagem = logs["nivel"].value_counts().rename_axis("Nível").reset_index(name="Quantidade")
    st.bar_chart(contagem, x="Nível", y="Quantidade")

    nivel = st.selectbox("Filtro por nível", ["Todos"] + indicadores)
    exibicao = logs if nivel == "Todos" else logs[logs["nivel"] == nivel]
    st.subheader("Eventos registrados")
    st.dataframe(exibicao.sort_values("data", ascending=False), use_container_width=True, hide_index=True)
