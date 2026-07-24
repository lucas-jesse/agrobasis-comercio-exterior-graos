"""
AgroBasis - Comercio Exterior de Graos
========================================
Ferramenta de inteligencia de mercado para analistas de commodities agricolas.
Fonte: API oficial do Comex Stat / MDIC (https://api-comexstat.mdic.gov.br)

Estrutura do arquivo:
  1. Configuracao da pagina e Design System
  2. Tabela mestra de NCM (produto / complexo / categoria)
  3. Camada de dados (busca, cache, normalizacao)
  4. Configuracao de metrica (Toneladas / US$ FOB / R$ estimado)
  5. Funcoes de periodo comparavel (YTD, ano parcial)
  6. Funcoes analiticas (medias, variacao, participacao, HHI, z-score, sazonalidade)
  7. Formatacao numerica brasileira
  8. Semantica de fluxo (export/import)
  9. Funcoes de grafico (Plotly)
  10. Insights automaticos
  11. Layout (filtros + 6 abas)

Dependencias: streamlit, pandas, plotly, requests (bibliotecas padrao: time, math, dataclasses, typing, datetime)
"""

from __future__ import annotations

import math
import time
from dataclasses import dataclass
from datetime import date, datetime
from typing import Optional

import pandas as pd
import plotly.graph_objects as go
import requests
import streamlit as st

# =====================================================================
# 1. CONFIGURACAO DA PAGINA E DESIGN SYSTEM
# =====================================================================
st.set_page_config(
    page_title="AgroBasis | Comércio Exterior de Grãos",
    layout="wide",
    initial_sidebar_state="collapsed",
)

VERDE_PRINCIPAL = "#1E4812"
VERDE_SECUNDARIO = "#54931B"
TEXTO = "#222222"
DOURADO = "#A17149"
PRETO = "#000000"
FUNDO = "#F8FAF8"
BORDA = "#E7ECE8"
OLIVA = "#6B7F3A"
MARROM_ESCURO = "#8A6A4F"
CINZA_NEUTRO = "#c9c9c9"

st.markdown(f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Geist:wght@400;500;600;700;800&family=Sora:wght@400;500;600;700&display=swap');

html, body, [class*="css"] {{ font-family: 'Geist', Arial, sans-serif; }}
.stApp {{ background-color: {FUNDO}; color: {TEXTO}; }}
.block-container {{ padding-top: 0.9rem; padding-bottom: 2rem; max-width: 1450px; }}

.page-badge {{
    display: inline-flex; align-items: center; gap: 6px;
    font-family: 'Sora', Arial, sans-serif;
    background: #EEF4E7; color: {VERDE_PRINCIPAL};
    border: 1px solid #d7e6c9; border-radius: 999px;
    padding: 6px 14px; font-size: 12px; font-weight: 700;
    letter-spacing: .2px; margin-bottom: 10px;
}}
.page-header {{ margin-bottom: 8px; padding-bottom: 14px; border-bottom: 1px solid {BORDA}; }}
.page-header-title {{ font-family: 'Geist', Arial, sans-serif; font-size: 26px; font-weight: 800; color: {TEXTO}; margin-bottom: 4px; }}
.page-header-subtitle {{ font-family: 'Sora', Arial, sans-serif; font-size: 14.5px; color: #6b6b6b; max-width: 760px; line-height: 1.5; }}
.data-status {{ font-family: 'Sora', Arial, sans-serif; font-size: 12px; color: #7a7a7a; margin: 6px 0 14px 0; }}
.data-status b {{ color: {VERDE_PRINCIPAL}; }}

.stSelectbox label, .stMultiSelect label, .stRadio label, .stNumberInput label, .stSlider label {{
    font-family: 'Sora', Arial, sans-serif; font-size: 12px !important; font-weight: 600 !important;
    color: {TEXTO} !important; text-transform: uppercase; letter-spacing: .05em;
}}
div[data-baseweb="select"] > div {{ background: #ffffff !important; border-color: {BORDA} !important; border-radius: 10px !important; }}

.stButton > button {{
    background: #ffffff; color: {VERDE_PRINCIPAL}; font-family: 'Geist', Arial, sans-serif;
    border: 1px solid {VERDE_PRINCIPAL}; border-radius: 10px; font-weight: 700;
    transition: background .15s ease, color .15s ease;
}}
.stButton > button:hover {{ background: {VERDE_SECUNDARIO}; color: #ffffff; border-color: {VERDE_SECUNDARIO}; }}

/* Cartões (filtros e gráficos) no mesmo padrão visual dos outros dashboards AgroBasis: */
/* fundo branco, cantos 18px, sombra leve esverdeada - igual .filter-bar/.chart-wrap do Design System. */
div[data-testid="stVerticalBlockBorderWrapper"] {{
    background: #ffffff !important; border: 1px solid {BORDA} !important; border-radius: 18px !important;
    box-shadow: 0 8px 24px rgba(30,72,18,0.05);
}}

.kpi-card {{
    background: #ffffff; border: 1px solid {BORDA}; border-radius: 18px; padding: 14px 16px;
    height: 100%; box-shadow: 0 8px 24px rgba(30,72,18,0.04);
}}
.kpi-card.highlight {{ border-left: 3px solid {VERDE_PRINCIPAL}; }}
.kpi-label {{ font-family: 'Sora', Arial, sans-serif; font-size: 11px; font-weight: 700; color: #7a7a7a; text-transform: uppercase; letter-spacing: .06em; margin-bottom: 4px; }}
.kpi-value {{ font-family: 'Geist', Arial, sans-serif; font-size: 21px; font-weight: 800; color: {TEXTO}; }}
.kpi-sub {{ font-family: 'Sora', Arial, sans-serif; font-size: 11.5px; color: #9a9a9a; margin-top: 3px; }}
.kpi-delta-pos {{ color: {VERDE_PRINCIPAL}; font-weight: 700; }}
.kpi-delta-neg {{ color: {MARROM_ESCURO}; font-weight: 700; }}
.kpi-delta-neutro {{ color: #7a7a7a; font-weight: 700; }}

.insight-box {{
    background: #fafbf9; border: 1px solid {BORDA}; border-left: 3px solid {VERDE_PRINCIPAL};
    border-radius: 0 12px 12px 0; padding: 12px 16px; margin-bottom: 6px;
    font-family: 'Sora', Arial, sans-serif; font-size: 13px; color: #3f3f3f; line-height: 1.6;
}}

.stTabs [data-baseweb="tab-list"] {{ gap: 4px; background: #ffffff; padding: 6px; border-radius: 14px; border: 1px solid {BORDA}; margin-bottom: 16px; flex-wrap: wrap; }}
.stTabs [data-baseweb="tab"] {{
    background: transparent; border: none; border-radius: 10px; padding: 9px 14px;
    color: #6b6b6b; font-family: 'Geist', Arial, sans-serif; font-size: 13px; font-weight: 600;
    transition: background .15s ease, color .15s ease;
}}
.stTabs [data-baseweb="tab"]:hover {{ background: rgba(84,147,27,0.10); color: {VERDE_PRINCIPAL}; }}
.stTabs [aria-selected="true"] {{ background: {VERDE_PRINCIPAL} !important; color: #ffffff !important; }}
.stTabs [aria-selected="true"]:hover {{ background: {VERDE_SECUNDARIO} !important; }}

div[data-testid="stDataFrame"] {{ border: 1px solid {BORDA}; border-radius: 14px; overflow: hidden; }}

.metodologia-item {{ font-family: 'Sora', Arial, sans-serif; font-size: 13px; color: #4a4a4a; line-height: 1.7; margin-bottom: 4px; }}
.metodologia-item b {{ color: {TEXTO}; }}

@media (max-width: 768px) {{
    .block-container {{ padding-left: 0.8rem; padding-right: 0.8rem; padding-top: 0.5rem; }}
    .kpi-value {{ font-size: 16px; }}
    div[data-testid="stHorizontalBlock"] {{ flex-direction: column !important; }}
    div[data-testid="stHorizontalBlock"] > div[data-testid="column"] {{ width: 100% !important; min-width: 100% !important; }}
}}
</style>
""", unsafe_allow_html=True)


# =====================================================================
# 2. TABELA MESTRA DE NCM (produto / complexo / categoria)
# =====================================================================
# Todos os codigos abaixo foram confirmados manualmente contra o endpoint
# oficial GET /tables/ncm (nunca inferidos). Ver LEIA-ME do projeto para o
# script de confirmacao (1_buscar_ncm.py).
NCM_TABLE: list[dict] = [
    # --- Complexo Soja ---
    {"ncm": 12010010, "produto": "Soja em Grão", "complexo": "Soja", "categoria": "Grão"},
    {"ncm": 12010090, "produto": "Soja em Grão", "complexo": "Soja", "categoria": "Grão"},
    {"ncm": 12011000, "produto": "Soja em Grão", "complexo": "Soja", "categoria": "Grão"},
    {"ncm": 12019000, "produto": "Soja em Grão", "complexo": "Soja", "categoria": "Grão"},
    {"ncm": 23040010, "produto": "Farelo de Soja", "complexo": "Soja", "categoria": "Farelo"},
    {"ncm": 23040090, "produto": "Farelo de Soja", "complexo": "Soja", "categoria": "Farelo"},
    {"ncm": 15071000, "produto": "Óleo de Soja", "complexo": "Soja", "categoria": "Óleo"},
    {"ncm": 15079010, "produto": "Óleo de Soja", "complexo": "Soja", "categoria": "Óleo"},
    {"ncm": 15079011, "produto": "Óleo de Soja", "complexo": "Soja", "categoria": "Óleo"},
    {"ncm": 15079019, "produto": "Óleo de Soja", "complexo": "Soja", "categoria": "Óleo"},
    {"ncm": 15079090, "produto": "Óleo de Soja", "complexo": "Soja", "categoria": "Óleo"},
    # --- Complexo Milho ---
    {"ncm": 10051000, "produto": "Milho em Grão", "complexo": "Milho", "categoria": "Grão"},
    {"ncm": 10059010, "produto": "Milho em Grão", "complexo": "Milho", "categoria": "Grão"},
    {"ncm": 10059090, "produto": "Milho em Grão", "complexo": "Milho", "categoria": "Grão"},
    # --- Complexo Trigo ---
    {"ncm": 10011010, "produto": "Trigo em Grão", "complexo": "Trigo", "categoria": "Grão"},
    {"ncm": 10011090, "produto": "Trigo em Grão", "complexo": "Trigo", "categoria": "Grão"},
    {"ncm": 10019900, "produto": "Trigo em Grão", "complexo": "Trigo", "categoria": "Grão"},
    {"ncm": 11010010, "produto": "Farinha de Trigo", "complexo": "Trigo", "categoria": "Farinha"},
    {"ncm": 23023010, "produto": "Farelo de Trigo", "complexo": "Trigo", "categoria": "Farelo"},
]

# Estrutura preparada, NAO ativada: "Outros Grãos" (arroz, sorgo, cevada,
# aveia). Os capítulos HS (1006/1007/1003/1004 respectivamente) são
# conhecidos, mas os códigos NCM de 8 dígitos e suas descrições completas
# não foram confirmados contra /tables/ncm nesta sessão - ativar somente
# depois de rodar a confirmação, seguindo o mesmo processo usado para
# soja/milho/trigo.
COMPLEXOS_PENDENTES = ["Arroz", "Sorgo", "Cevada", "Aveia"]

NCM_TO_PRODUTO: dict[str, str] = {str(i["ncm"]): i["produto"] for i in NCM_TABLE}
NCM_TO_COMPLEXO: dict[str, str] = {str(i["ncm"]): i["complexo"] for i in NCM_TABLE}
TODOS_NCM: list[int] = sorted({i["ncm"] for i in NCM_TABLE})

COMPLEXOS: list[str] = sorted({i["complexo"] for i in NCM_TABLE})
PRODUTOS_POR_COMPLEXO: dict[str, list[str]] = {
    c: sorted({i["produto"] for i in NCM_TABLE if i["complexo"] == c}) for c in COMPLEXOS
}

BASE_URL = "https://api-comexstat.mdic.gov.br"
GENERAL_ENDPOINT = f"{BASE_URL}/general"

# O MDIC publica o dado consolidado só uma vez por mês (até o 5º dia útil
# do mês seguinte - calendário oficial em balanca.economia.gov.br/balanca/
# cronograma), não em tempo real. Um cache de poucas horas força buscar de
# novo o mesmo dado várias vezes ao dia sem necessidade. 4 dias é um meio
# termo seguro: reduz bastante a espera no dia a dia, e ainda pega uma
# divulicação nova dentro de poucos dias dela sair. Ajuste este número se
# quiser cache mais longo ou mais curto.
CACHE_TTL_SECONDS = 60 * 60 * 24 * 4  # 4 dias
CACHE_TTL_DIAS_TEXTO = "4 dias"


# =====================================================================
# 3. CAMADA DE DADOS (busca, cache, normalizacao)
# =====================================================================
class ComexStatError(Exception):
    """Erro amigável para exibir ao usuário, sem stack trace cru."""


def _extrair_lista(payload):
    """Normaliza a resposta da API (formatos variam entre lista direta e dict aninhado)."""
    if isinstance(payload, list):
        return payload
    if isinstance(payload, dict):
        if isinstance(payload.get("data"), list):
            return payload["data"]
        if isinstance(payload.get("data"), dict):
            interno = payload["data"]
            for chave in ("list", "rows", "items", "results"):
                if isinstance(interno.get(chave), list):
                    return interno[chave]
            for valor in interno.values():
                if isinstance(valor, list):
                    return valor
        for valor in payload.values():
            if isinstance(valor, list):
                return valor
    return []


def obter_coluna_existente(df: pd.DataFrame, candidatas: list[str]) -> Optional[str]:
    """Retorna o primeiro nome de coluna existente dentre as candidatas (nomes variam entre versões da API)."""
    for c in candidatas:
        if c in df.columns:
            return c
    return None


def normalizar_resposta_api(registros: list[dict]) -> pd.DataFrame:
    """Converte a lista de registros da API num DataFrame tipado e com colunas de produto/complexo mapeadas."""
    if not registros:
        return pd.DataFrame()

    df = pd.DataFrame(registros)

    coluna_ncm = obter_coluna_existente(df, ["coNcm", "co_ncm", "ncmCode"])
    if coluna_ncm:
        df["ncm_codigo"] = df[coluna_ncm].astype(str)
        df["produto"] = df["ncm_codigo"].map(NCM_TO_PRODUTO).fillna("Não classificado")
        df["complexo"] = df["ncm_codigo"].map(NCM_TO_COMPLEXO).fillna("Não classificado")
    else:
        df["ncm_codigo"] = None
        df["produto"] = "Não classificado"
        df["complexo"] = "Não classificado"

    for col in ("metricFOB", "metricKG"):
        df[col] = pd.to_numeric(df.get(col, 0), errors="coerce").fillna(0.0)
    df["monthNumber"] = pd.to_numeric(df.get("monthNumber", 0), errors="coerce").fillna(0).astype(int)
    df["year"] = pd.to_numeric(df.get("year", 0), errors="coerce").fillna(0).astype(int)

    if "country" not in df.columns:
        df["country"] = None
    if "state" not in df.columns:
        df["state"] = None

    return df


@st.cache_data(ttl=CACHE_TTL_SECONDS, show_spinner=False)  # cache de 4 dias, por (flow, ano) - ver CACHE_TTL_SECONDS
def _buscar_dados_ano(flow: str, ano: int) -> pd.DataFrame:
    """
    Busca os dados de UM ano (12 meses, ou os meses já publicados) para
    todos os produtos monitorados. Cache granular por ano: um ano a mais
    no filtro não força reconsultar os anos já cacheados.

    IMPORTANTE: meses ainda não publicados pelo MDIC simplesmente não
    aparecem na resposta da API - o código NUNCA preenche esses meses
    com zero (ver secao 5, funcoes de periodo comparavel).
    """
    body = {
        "flow": flow,
        "monthDetail": True,
        "period": {"from": f"{ano}-01", "to": f"{ano}-12"},
        "filters": [{"filter": "ncm", "values": TODOS_NCM}],
        "details": ["ncm", "country", "state"],
        "metrics": ["metricFOB", "metricKG"],
    }

    backoffs = [10, 20, 40, 60]
    ultimo_erro = None

    for tentativa in range(1, 5):
        try:
            resp = requests.post(GENERAL_ENDPOINT, json=body, params={"language": "pt"}, timeout=45)
        except requests.exceptions.RequestException:
            ultimo_erro = "conexao"
            time.sleep(backoffs[tentativa - 1])
            continue

        if resp.status_code == 200:
            registros = _extrair_lista(resp.json())
            return normalizar_resposta_api(registros)

        if resp.status_code == 429:
            time.sleep(backoffs[tentativa - 1])
            ultimo_erro = "rate_limit"
            continue

        if resp.status_code == 400:
            raise ComexStatError(f"Consulta rejeitada pela API para o ano {ano} (parâmetros inválidos): {resp.text[:200]}")

        ultimo_erro = f"http_{resp.status_code}"
        time.sleep(backoffs[tentativa - 1])

    if ultimo_erro == "rate_limit":
        raise ComexStatError(
            f"O Comex Stat está limitando as requisições ao buscar {ano}. "
            "Tente novamente em alguns minutos, ou reduza a quantidade de anos selecionados."
        )
    raise ComexStatError(f"Não foi possível obter os dados de {ano} no Comex Stat agora. Tente novamente em instantes.")


def buscar_dados_multi_ano(flow: str, anos: list[int]) -> pd.DataFrame:
    """Busca os anos pedidos um a um (cada um cacheado individualmente), com progresso visível."""
    anos_ordenados = sorted(set(anos))
    aviso = st.empty()
    frames = []
    for i, ano in enumerate(anos_ordenados, start=1):
        aviso.info(f"⏳ Buscando dados de {ano} no Comex Stat... ({i}/{len(anos_ordenados)})")
        df_ano = _buscar_dados_ano(flow, ano)
        if not df_ano.empty:
            frames.append(df_ano)
    aviso.empty()
    if not frames:
        return pd.DataFrame()
    return pd.concat(frames, ignore_index=True)


# =====================================================================
# 4. CONFIGURACAO DE METRICA (Toneladas / US$ FOB / R$ estimado)
# =====================================================================
@dataclass
class ConfigMetrica:
    opcao: str            # rótulo escolhido pelo usuário
    coluna_origem: str     # 'metricKG' ou 'metricFOB'
    prefixo: str
    sufixo: str
    titulo_eixo: str
    e_estimativa: bool
    fonte_nota: str


def obter_config_metrica(opcao: str, taxa_cambio: float) -> ConfigMetrica:
    """Centraliza tudo que muda quando o usuário troca de métrica - evita condicionais espalhadas pelo código."""
    if opcao == "Toneladas":
        return ConfigMetrica(
            opcao=opcao, coluna_origem="metricKG", prefixo="", sufixo=" t",
            titulo_eixo="Toneladas", e_estimativa=False,
            fonte_nota="Fonte: Comex Stat/MDIC (peso líquido)",
        )
    if opcao == "US$ FOB":
        return ConfigMetrica(
            opcao=opcao, coluna_origem="metricFOB", prefixo="US$ ", sufixo="", titulo_eixo="US$ FOB",
            e_estimativa=False, fonte_nota="Fonte: Comex Stat/MDIC (valor FOB oficial)",
        )
    # "R$ estimado"
    return ConfigMetrica(
        opcao=opcao, coluna_origem="metricFOB", prefixo="R$ ", sufixo="",
        titulo_eixo=f"R$ estimado (câmbio R$/US$ {taxa_cambio:.2f})",
        e_estimativa=True,
        fonte_nota=f"Fonte: Comex Stat/MDIC, valor FOB convertido pela taxa informada pelo usuário (R$ {taxa_cambio:.2f}/US$) — NÃO é a taxa histórica de cada mês.",
    )


def aplicar_metrica(df: pd.DataFrame, config: ConfigMetrica, taxa_cambio: float) -> pd.DataFrame:
    """Adiciona a coluna 'valor_metrica' ao DataFrame de acordo com a métrica escolhida."""
    if df.empty:
        df = df.copy()
        df["valor_metrica"] = pd.Series(dtype=float)
        return df
    df = df.copy()
    if config.coluna_origem == "metricKG":
        df["valor_metrica"] = df["metricKG"] / 1000.0  # kg -> toneladas
    elif config.opcao == "R$ estimado":
        df["valor_metrica"] = df["metricFOB"] * taxa_cambio
    else:
        df["valor_metrica"] = df["metricFOB"]
    return df


# =====================================================================
# 5. PERIODO COMPARAVEL (YTD justo, ano parcial)
# =====================================================================
def ultimo_mes_disponivel(df: pd.DataFrame, ano: int) -> int:
    """Maior monthNumber presente nos dados para o ano (0 se não houver nada) - NUNCA assume mês 12."""
    sub = df[df["year"] == ano]
    if sub.empty:
        return 0
    return int(sub["monthNumber"].max())


def mes_corte_comparavel(df: pd.DataFrame, anos_selecionados: list[int]) -> int:
    """
    Mês até o qual a comparação entre os anos selecionados é justa: o
    último mês disponível do ano MAIS RECENTE selecionado. Anos antigos
    completos são truncados no mesmo mês para a comparação YTD.
    """
    if not anos_selecionados:
        return 12
    ano_recente = max(anos_selecionados)
    mes = ultimo_mes_disponivel(df, ano_recente)
    return mes if mes > 0 else 12


def status_dados(df: pd.DataFrame, anos_selecionados: list[int]) -> str:
    """Texto tipo 'Dados disponíveis até Abril/2026' para exibir no cabeçalho."""
    if not anos_selecionados or df.empty:
        return "Sem dados carregados"
    ano_recente = max(anos_selecionados)
    mes = ultimo_mes_disponivel(df, ano_recente)
    if mes == 0:
        return f"Sem dados publicados para {ano_recente}"
    return f"Dados disponíveis até {MESES_PT[mes - 1]}/{ano_recente}"


def acumulado_ytd(df: pd.DataFrame, ano: int, mes_corte: int, coluna_valor: str = "valor_metrica") -> float:
    """Soma da métrica para o ano, considerando SOMENTE meses 1..mes_corte (nunca meses além do publicado)."""
    sub = df[(df["year"] == ano) & (df["monthNumber"] <= mes_corte)]
    return float(sub[coluna_valor].sum())


def ano_esta_completo(df: pd.DataFrame, ano: int) -> bool:
    return ultimo_mes_disponivel(df, ano) >= 12


# =====================================================================
# 6. FUNCOES ANALITICAS
# =====================================================================
def calcular_variacao(atual: float, anterior: float) -> tuple[float, Optional[float]]:
    """Retorna (diferença absoluta, variação percentual ou None se base for zero)."""
    diff = atual - anterior
    if anterior == 0:
        return diff, None
    return diff, (diff / abs(anterior)) * 100.0


def calcular_pontos_percentuais(pct_atual: float, pct_anterior: float) -> float:
    return pct_atual - pct_anterior


def calcular_preco_medio_fob_ton(fob: float, kg: float) -> Optional[float]:
    """US$ FOB por tonelada. Trata divisão por zero retornando None (não 0 ou inf)."""
    toneladas = kg / 1000.0
    if toneladas <= 0:
        return None
    return fob / toneladas


def calcular_participacao(df: pd.DataFrame, coluna_grupo: str, coluna_valor: str = "valor_metrica") -> pd.Series:
    """Participação percentual de cada categoria em coluna_grupo sobre o total."""
    total = df[coluna_valor].sum()
    if total == 0:
        return pd.Series(dtype=float)
    return (df.groupby(coluna_grupo)[coluna_valor].sum() / total * 100.0).sort_values(ascending=False)


def calcular_hhi(participacoes_pct: pd.Series) -> Optional[float]:
    """
    Indice Herfindahl-Hirschman (0-10000) a partir de uma série de
    participações em PERCENTUAL (0-100). None se não houver dados.
    """
    if participacoes_pct.empty:
        return None
    return float((participacoes_pct ** 2).sum())


def interpretar_hhi(hhi: Optional[float]) -> str:
    if hhi is None:
        return "sem dados suficientes"
    if hhi < 1500:
        return "baixa concentração"
    if hhi < 2500:
        return "concentração moderada"
    return "alta concentração"


def tabela_participacao_mercado(df_produto: pd.DataFrame, coluna_grupo: str, ano: int, mes_corte: int,
                                 ano_anterior: Optional[int] = None) -> pd.DataFrame:
    """
    Monta a tabela de participação de cada país/estado no total do período
    (YTD, até mes_corte): valor absoluto, participação % e, se houver ano
    de comparação, a variação em pontos percentuais de participação.
    """
    sub = df_produto[(df_produto["year"] == ano) & (df_produto["monthNumber"] <= mes_corte)]
    valores = sub.groupby(coluna_grupo)["valor_metrica"].sum().sort_values(ascending=False)
    participacao = calcular_participacao(sub, coluna_grupo)
    tabela = pd.DataFrame({"valor": valores, "participacao_pct": participacao.reindex(valores.index)})

    if ano_anterior is not None:
        sub_ant = df_produto[(df_produto["year"] == ano_anterior) & (df_produto["monthNumber"] <= mes_corte)]
        participacao_ant = calcular_participacao(sub_ant, coluna_grupo)
        tabela["participacao_pct_anterior"] = participacao_ant.reindex(tabela.index)
        tabela["variacao_pp"] = tabela["participacao_pct"] - tabela["participacao_pct_anterior"]

    tabela["participacao_acumulada_pct"] = tabela["participacao_pct"].cumsum()
    return tabela


def calcular_media_historica_mensal(df: pd.DataFrame, anos_base: list[int], mes_corte: Optional[int] = None,
                                     coluna_valor: str = "valor_metrica") -> pd.DataFrame:
    """
    Média mensal (por monthNumber) entre os anos_base. Se mes_corte for
    passado, considera só meses <= mes_corte (para comparação justa).
    Retorna DataFrame com colunas monthNumber, media, minimo, maximo.
    """
    sub = df[df["year"].isin(anos_base)]
    if mes_corte is not None:
        sub = sub[sub["monthNumber"] <= mes_corte]
    if sub.empty:
        return pd.DataFrame(columns=["monthNumber", "media", "minimo", "maximo"])
    agrupado = sub.groupby(["year", "monthNumber"])[coluna_valor].sum().reset_index()
    resumo = agrupado.groupby("monthNumber")[coluna_valor].agg(["mean", "min", "max"]).reset_index()
    resumo.columns = ["monthNumber", "media", "minimo", "maximo"]
    return resumo


def calcular_zscore_mensal(valor_mes: float, historico_mes: pd.Series) -> Optional[float]:
    """Z-score do valor do mês contra o histórico do mesmo mês em anos anteriores. None se amostra < 3."""
    historico_mes = historico_mes.dropna()
    if len(historico_mes) < 3:
        return None
    media = historico_mes.mean()
    desvio = historico_mes.std(ddof=1)
    if desvio == 0 or math.isnan(desvio):
        return None
    return (valor_mes - media) / desvio


def interpretar_zscore(z: Optional[float]) -> str:
    if z is None:
        return "amostra histórica insuficiente"
    if z <= -2:
        return "muito abaixo da média"
    if z <= -1:
        return "abaixo da média"
    if z < 1:
        return "dentro da faixa normal"
    if z < 2:
        return "acima da média"
    return "muito acima da média"


def calcular_indice_sazonal(df_ano: pd.DataFrame, coluna_valor: str = "valor_metrica") -> pd.Series:
    """Índice sazonal simples: valor do mês / média mensal do próprio ano. 1.0 = mês típico do ano."""
    por_mes = df_ano.groupby("monthNumber")[coluna_valor].sum()
    media_do_ano = por_mes.mean()
    if media_do_ano == 0 or por_mes.empty:
        return pd.Series(dtype=float)
    return por_mes / media_do_ano


# =====================================================================
# 7. FORMATACAO NUMERICA BRASILEIRA
# =====================================================================
MESES_PT = ["Jan", "Fev", "Mar", "Abr", "Mai", "Jun", "Jul", "Ago", "Set", "Out", "Nov", "Dez"]
MESES_PT_LONGO = ["Janeiro", "Fevereiro", "Março", "Abril", "Maio", "Junho", "Julho",
                  "Agosto", "Setembro", "Outubro", "Novembro", "Dezembro"]


def formatar_numero_br(valor: Optional[float], decimais: int = 0) -> str:
    if valor is None or (isinstance(valor, float) and math.isnan(valor)):
        return "—"
    if math.isinf(valor):
        return "—"
    if round(valor, decimais) == 0:
        valor = 0.0  # evita exibir "-0" quando o valor arredondado é efetivamente zero
    texto = f"{valor:,.{decimais}f}"
    return texto.replace(",", "␟").replace(".", ",").replace("␟", ".")


def formatar_escala(valor: Optional[float], sufixo_base: str, prefixo: str = "") -> str:
    """Escala automática (mil / milhões / bilhões) com formatação brasileira."""
    if valor is None or (isinstance(valor, float) and (math.isnan(valor) or math.isinf(valor))):
        return "—"
    abs_v = abs(valor)
    if abs_v >= 1e9:
        return f"{prefixo}{formatar_numero_br(valor / 1e9, 2)} bi{sufixo_base}"
    if abs_v >= 1e6:
        return f"{prefixo}{formatar_numero_br(valor / 1e6, 2)} mi{sufixo_base}"
    if abs_v >= 1e3:
        return f"{prefixo}{formatar_numero_br(valor / 1e3, 1)} mil{sufixo_base}"
    return f"{prefixo}{formatar_numero_br(valor, 0)}{sufixo_base}"


def formatar_toneladas(valor_toneladas: Optional[float]) -> str:
    return formatar_escala(valor_toneladas, " t")


def formatar_moeda(valor: Optional[float], prefixo: str = "US$ ") -> str:
    return formatar_escala(valor, "", prefixo=prefixo)


def formatar_percentual(valor: Optional[float], decimais: int = 1) -> str:
    if valor is None or (isinstance(valor, float) and math.isnan(valor)):
        return "—"
    return f"{formatar_numero_br(valor, decimais)}%"


def formatar_pontos_percentuais(valor: Optional[float], decimais: int = 1) -> str:
    if valor is None or (isinstance(valor, float) and math.isnan(valor)):
        return "—"
    sinal = "+" if valor >= 0 else ""
    return f"{sinal}{formatar_numero_br(valor, decimais)} p.p."


def formatar_por_metrica(valor: Optional[float], config: "ConfigMetrica") -> str:
    if config.coluna_origem == "metricKG":
        return formatar_toneladas(valor)
    return formatar_moeda(valor, prefixo=config.prefixo)


# =====================================================================
# 8. SEMANTICA DE FLUXO (exportação x importação)
# =====================================================================
@dataclass
class RotulosFluxo:
    acao: str            # "Exportações" / "Importações"
    acao_verbo: str       # "exportou" / "importou"
    pais_label: str        # "País de destino" / "País de origem"
    estado_label: str      # "Estado de origem" / "Estado de destino"
    corredor_saida_entrada: str  # "saída" / "entrada"


def rotulos_para_fluxo(flow: str) -> RotulosFluxo:
    if flow == "export":
        return RotulosFluxo(
            acao="Exportações", acao_verbo="exportou",
            pais_label="País de destino", estado_label="Estado de origem",
            corredor_saida_entrada="saída",
        )
    return RotulosFluxo(
        acao="Importações", acao_verbo="importou",
        pais_label="País de origem", estado_label="Estado de destino",
        corredor_saida_entrada="entrada",
    )


# =====================================================================
# 9. FUNCOES DE GRAFICO (Plotly)
# =====================================================================
def _interpolar_cor(cor_a: str, cor_b: str, fracao: float) -> str:
    a = tuple(int(cor_a.lstrip("#")[i:i+2], 16) for i in (0, 2, 4))
    b = tuple(int(cor_b.lstrip("#")[i:i+2], 16) for i in (0, 2, 4))
    rgb = tuple(round(a[i] + (b[i] - a[i]) * fracao) for i in range(3))
    return f"#{rgb[0]:02x}{rgb[1]:02x}{rgb[2]:02x}"


def cores_para_anos(anos_ordenados: list[int]) -> dict[int, str]:
    """Cinza neutro (ano mais antigo) -> verde principal (ano mais recente)."""
    if len(anos_ordenados) == 1:
        return {anos_ordenados[0]: VERDE_PRINCIPAL}
    n = len(anos_ordenados)
    return {ano: _interpolar_cor(CINZA_NEUTRO, VERDE_PRINCIPAL, i / (n - 1)) for i, ano in enumerate(anos_ordenados)}


def renderizar_grafico(fig: go.Figure, nome_arquivo: str, altura_padrao: int, modo_apresentacao: bool = False) -> None:
    """
    Renderiza o gráfico e configura o botão de download do Plotly.

    - Em modo apresentação, a altura em tela aumenta um pouco (soma fixa, não
      multiplica - evita ficar exagerado em gráficos que já são altos).
    - O PNG baixado usa uma proporção fixa 4:3 (1350x1013), independente da
      largura do container na tela - evita baixar um gráfico "largo e baixo".
    """
    altura_tela = altura_padrao + 160 if modo_apresentacao else altura_padrao
    fig.update_layout(height=altura_tela)
    largura_export = 1350
    altura_export = int(largura_export * 0.75)
    config = {
        "displaylogo": False,
        "toImageButtonOptions": {
            "format": "png", "filename": nome_arquivo, "scale": 2,
            "width": largura_export, "height": altura_export,
        },
    }
    st.plotly_chart(fig, width="stretch", config=config)


def _marca_dagua(fig: go.Figure) -> None:
    fig.add_annotation(
        text="AgroBasis", x=0.5, y=0.5, xref="paper", yref="paper",
        showarrow=False, font=dict(size=38, color="rgba(30,72,18,0.032)"), textangle=-20,
    )


def _fonte_rodape(fig: go.Figure, texto: str, y: float = -0.13) -> None:
    fig.add_annotation(
        text=texto, xref="paper", yref="paper", x=1, y=y, showarrow=False,
        font=dict(size=10, color="#9a9a9a"), align="right",
    )


def _titulo_com_produto(base: str, produto_label: str) -> str:
    return f"{produto_label} — {base}"


def _layout_com_legenda_abaixo(fig: go.Figure, titulo: str, config: "ConfigMetrica", titulo_legenda: str = "Ano") -> None:
    """
    Padrão compartilhado pelos gráficos que comparam anos: título no topo
    (sozinho, sem disputar espaço com a legenda) e legenda horizontal
    ABAIXO do gráfico.

    IMPORTANTE sobre as frações de posição (y): o botão de download exporta
    SEMPRE numa altura fixa de 1013px (ver renderizar_grafico), diferente
    da altura da tela. Uma fração como y=-0.22 cabe bem numa tela de
    ~430px (~95px de vão), mas na exportação de 1013px vira ~223px - um
    vão enorme em branco. Por isso as frações abaixo são calibradas para
    caber dentro da margem em pixels (margin.bottom=100px ≈ 0,10 do
    canvas de exportação), não para a altura de tela.
    """
    fig.update_layout(
        template="plotly_white",
        title=dict(text=titulo, x=0.5, xanchor="center"),
        margin=dict(l=20, r=20, t=55, b=100),
        legend=dict(orientation="h", yanchor="top", y=-0.08, xanchor="center", x=0.5, title=titulo_legenda,
                    font=dict(size=11)),
    )
    _marca_dagua(fig)
    _fonte_rodape(fig, config.fonte_nota, y=-0.095)


def grafico_sazonalidade(df_produto: pd.DataFrame, anos_selecionados: list[int], anos_baseline: list[int],
                          config: ConfigMetrica, rotulos: RotulosFluxo, produto_label: str) -> go.Figure:
    """
    Barras por mês, uma cor por ano (só até o último mês publicado de cada
    ano - nunca zera mês futuro), com linha de média histórica pontilhada.
    """
    anos_ordenados = sorted(anos_selecionados)
    cores = cores_para_anos(anos_ordenados)
    fig = go.Figure()

    for ano in anos_ordenados:
        ultimo_mes = ultimo_mes_disponivel(df_produto, ano)
        if ultimo_mes == 0:
            continue
        sub = (
            df_produto[(df_produto["year"] == ano) & (df_produto["monthNumber"] <= ultimo_mes)]
            .groupby("monthNumber")["valor_metrica"].sum()
            .reindex(range(1, ultimo_mes + 1), fill_value=0)
        )
        fig.add_trace(go.Bar(
            x=[MESES_PT[m - 1] for m in sub.index], y=sub.values, name=str(ano),
            marker_color=cores[ano],
            hovertemplate="%{x}/" + str(ano) + "<br>%{y:,.0f}<extra></extra>",
        ))

    media_hist = calcular_media_historica_mensal(df_produto, anos_baseline)
    if not media_hist.empty:
        fig.add_trace(go.Scatter(
            x=[MESES_PT[int(m) - 1] for m in media_hist["monthNumber"]], y=media_hist["media"],
            mode="lines+markers", name=f"Média {min(anos_baseline)}–{max(anos_baseline)}",
            line=dict(color=DOURADO, width=2.5, dash="dot"), marker=dict(size=6),
        ))

    fig.update_layout(barmode="group", hovermode="x unified")
    _layout_com_legenda_abaixo(fig, _titulo_com_produto(f"{rotulos.acao} mensais ({config.titulo_eixo})", produto_label), config)
    return fig


def grafico_acumulado(df_produto: pd.DataFrame, anos_selecionados: list[int], anos_baseline: list[int],
                       mes_corte: int, config: ConfigMetrica, rotulos: RotulosFluxo, produto_label: str) -> go.Figure:
    """Linha de acumulado (YTD) por ano, todas truncadas no mesmo mes_corte para comparação justa."""
    anos_ordenados = sorted(anos_selecionados)
    cores = cores_para_anos(anos_ordenados)
    fig = go.Figure()

    for ano in anos_ordenados:
        ultimo_mes_ano = min(mes_corte, ultimo_mes_disponivel(df_produto, ano) or mes_corte)
        sub = (
            df_produto[(df_produto["year"] == ano) & (df_produto["monthNumber"] <= ultimo_mes_ano)]
            .groupby("monthNumber")["valor_metrica"].sum()
            .reindex(range(1, ultimo_mes_ano + 1), fill_value=0)
            .cumsum()
        )
        if sub.empty:
            continue
        fig.add_trace(go.Scatter(
            x=[MESES_PT[m - 1] for m in sub.index], y=sub.values, mode="lines+markers", name=str(ano),
            line=dict(color=cores[ano], width=2.5), marker=dict(size=5),
        ))

    media_hist = calcular_media_historica_mensal(df_produto, anos_baseline, mes_corte=mes_corte)
    if not media_hist.empty:
        media_acum = media_hist.sort_values("monthNumber")["media"].cumsum()
        fig.add_trace(go.Scatter(
            x=[MESES_PT[int(m) - 1] for m in media_hist.sort_values("monthNumber")["monthNumber"]],
            y=media_acum.values, mode="lines", name=f"Média {min(anos_baseline)}–{max(anos_baseline)}",
            line=dict(color=DOURADO, width=2, dash="dot"),
        ))

    fig.update_layout(hovermode="x unified")
    _layout_com_legenda_abaixo(
        fig, _titulo_com_produto(f"Acumulado até {MESES_PT[mes_corte - 1]} ({config.titulo_eixo})", produto_label), config,
    )
    return fig


def grafico_ranking_multi_ano(df_produto: pd.DataFrame, coluna_grupo: str, anos_selecionados: list[int],
                               top_n: int, titulo: str, config: ConfigMetrica, produto_label: str,
                               mes_corte: Optional[int] = None) -> go.Figure:
    """
    Se mes_corte for informado, cada ano é truncado nos mesmos meses
    (1..mes_corte) antes de somar - garante comparação justa entre um ano
    completo e um ano ainda em andamento (mesmo princípio do YTD usado na
    Visão Geral).
    """
    if mes_corte is not None:
        df_produto = df_produto[df_produto["monthNumber"] <= mes_corte]

    anos_ordenados = sorted(anos_selecionados)
    cores = cores_para_anos(anos_ordenados)
    ano_ref = anos_ordenados[-1]

    base = (
        df_produto[df_produto["year"] == ano_ref]
        .groupby(coluna_grupo)["valor_metrica"].sum()
        .sort_values(ascending=False).head(top_n)
    )
    ordem = base.index.tolist()

    fig = go.Figure()
    for ano in anos_ordenados:
        sub = (
            df_produto[df_produto["year"] == ano]
            .groupby(coluna_grupo)["valor_metrica"].sum()
            .reindex(ordem, fill_value=0)
        )
        fig.add_trace(go.Bar(x=sub.index, y=sub.values, name=str(ano), marker_color=cores[ano]))

    fig.update_layout(barmode="group", xaxis=dict(tickangle=-40))
    sufixo_periodo = f"acumulado até {MESES_PT[mes_corte - 1]}" if mes_corte is not None else f"top {top_n} em {ano_ref}"
    _layout_com_legenda_abaixo(
        fig, _titulo_com_produto(f"{titulo} — {sufixo_periodo} ({config.titulo_eixo})", produto_label), config,
    )
    return fig


def grafico_sankey_estado_pais(df_produto_ano: pd.DataFrame, top_estados: int, top_paises: int,
                                config: ConfigMetrica, rotulos: RotulosFluxo, produto_label: str) -> Optional[go.Figure]:
    """
    Sankey Estado -> País (ou País -> Estado, dependendo do fluxo), usando
    dados que JA VEM na mesma granularidade da consulta principal (sem
    inventar dimensão de porto/URF, que não foi confirmada na API).
    """
    sub = df_produto_ano.dropna(subset=["state", "country"])
    sub = sub[(sub["state"] != "") & (sub["country"] != "")]
    if sub.empty:
        return None

    agrupado = sub.groupby(["state", "country"])["valor_metrica"].sum().reset_index()
    top_e = agrupado.groupby("state")["valor_metrica"].sum().sort_values(ascending=False).head(top_estados).index
    top_p = agrupado.groupby("country")["valor_metrica"].sum().sort_values(ascending=False).head(top_paises).index

    agrupado["state_lbl"] = agrupado["state"].where(agrupado["state"].isin(top_e), "Outros estados")
    agrupado["country_lbl"] = agrupado["country"].where(agrupado["country"].isin(top_p), "Outros países")
    agrupado = agrupado.groupby(["state_lbl", "country_lbl"])["valor_metrica"].sum().reset_index()

    estados_nos = sorted(agrupado["state_lbl"].unique().tolist())
    paises_nos = sorted(agrupado["country_lbl"].unique().tolist())
    todos_nos = estados_nos + paises_nos
    indice = {nome: i for i, nome in enumerate(todos_nos)}

    cores_nos = [VERDE_PRINCIPAL if n in estados_nos else DOURADO for n in todos_nos]

    fig = go.Figure(go.Sankey(
        node=dict(label=todos_nos, color=cores_nos, pad=14, thickness=16,
                  line=dict(color=BORDA, width=0.5)),
        link=dict(
            source=agrupado["state_lbl"].map(indice),
            target=agrupado["country_lbl"].map(indice),
            value=agrupado["valor_metrica"],
            color="rgba(84,147,27,0.25)",
        ),
    ))
    origem_destino = f"{rotulos.estado_label} → {rotulos.pais_label}"
    fig.update_layout(
        title=dict(text=_titulo_com_produto(f"Fluxo {origem_destino} ({config.titulo_eixo})", produto_label), x=0.5, xanchor="center"),
        font=dict(family="Sora, Arial, sans-serif", size=12, color=TEXTO),
        margin=dict(l=10, r=10, t=55, b=60),
    )
    _fonte_rodape(fig, config.fonte_nota, y=-0.05)
    return fig


# =====================================================================
# 10. INSIGHTS AUTOMATICOS
# =====================================================================
def gerar_insights(df_produto: pd.DataFrame, df_complexo: pd.DataFrame, anos_selecionados: list[int],
                    anos_baseline: list[int], mes_corte: int, config: ConfigMetrica,
                    rotulos: RotulosFluxo, produto_label: str) -> list[str]:
    """Gera de 3 a 6 frases objetivas com base nos dados já filtrados. Sem julgamento de valor."""
    insights: list[str] = []
    if not anos_selecionados:
        return insights
    ano_atual = max(anos_selecionados)

    acumulado_atual = acumulado_ytd(df_produto, ano_atual, mes_corte)
    frase_periodo = f"até {MESES_PT_LONGO[mes_corte - 1].lower()}" if mes_corte < 12 else "no ano completo"
    insights.append(
        f"{rotulos.acao} de {produto_label} somam {formatar_por_metrica(acumulado_atual, config)} em {ano_atual} "
        f"({frase_periodo})."
    )

    anos_restantes = [a for a in anos_selecionados if a != ano_atual]
    if anos_restantes:
        ano_anterior = max(anos_restantes)
        acumulado_anterior = acumulado_ytd(df_produto, ano_anterior, mes_corte)
        _, var_pct = calcular_variacao(acumulado_atual, acumulado_anterior)
        if var_pct is not None:
            direcao = "acima" if var_pct >= 0 else "abaixo"
            insights.append(
                f"O acumulado está {formatar_percentual(abs(var_pct))} {direcao} do mesmo período de {ano_anterior}."
            )

    media_hist = calcular_media_historica_mensal(df_produto, anos_baseline, mes_corte=mes_corte)
    if not media_hist.empty:
        media_acumulada = media_hist["media"].sum()
        _, var_media_pct = calcular_variacao(acumulado_atual, media_acumulada)
        if var_media_pct is not None:
            direcao = "acima" if var_media_pct >= 0 else "abaixo"
            insights.append(
                f"Frente à média de {min(anos_baseline)}–{max(anos_baseline)} para o mesmo período, "
                f"o resultado está {formatar_percentual(abs(var_media_pct))} {direcao}."
            )

    sub_periodo = df_produto[(df_produto["year"] == ano_atual) & (df_produto["monthNumber"] <= mes_corte)]
    if not sub_periodo.empty and sub_periodo["country"].notna().any():
        participacao_paises = calcular_participacao(sub_periodo, "country")
        if not participacao_paises.empty:
            principal_pais = participacao_paises.index[0]
            pct_atual = participacao_paises.iloc[0]
            frase = f"{principal_pais} responde por {formatar_percentual(pct_atual)} do período em {produto_label.lower()}."
            sub_anterior = df_produto[(df_produto["year"].isin(anos_restantes)) & (df_produto["monthNumber"] <= mes_corte)] if anos_restantes else pd.DataFrame()
            if not sub_anterior.empty:
                part_ant = calcular_participacao(sub_anterior[sub_anterior["year"] == max(anos_restantes)], "country")
                if principal_pais in part_ant.index:
                    pp = calcular_pontos_percentuais(pct_atual, part_ant[principal_pais])
                    frase += f" Variação de {formatar_pontos_percentuais(pp)} em relação ao ano anterior."
            insights.append(frase)

    if not sub_periodo.empty and sub_periodo["state"].notna().any():
        participacao_estados = calcular_participacao(sub_periodo, "state")
        if not participacao_estados.empty:
            insights.append(
                f"{participacao_estados.index[0]} é o principal estado, com "
                f"{formatar_percentual(participacao_estados.iloc[0])} do período."
            )

    preco_atual = calcular_preco_medio_fob_ton(sub_periodo["metricFOB"].sum(), sub_periodo["metricKG"].sum())
    if preco_atual is not None:
        insights.append(f"O preço médio FOB implícito no período é de US$ {formatar_numero_br(preco_atual, 0)}/t.")

    if config.e_estimativa:
        insights.append("Valores em R$ são estimativas com base na taxa de câmbio informada pelo usuário, não na taxa histórica de cada mês.")

    return insights[:6]


# =====================================================================
# 11. LAYOUT
# =====================================================================
st.markdown('<div class="page-badge">🌾 Comércio Exterior · Grãos</div>', unsafe_allow_html=True)
st.markdown("""
<div class="page-header">
  <div class="page-header-title">Exportação e Importação de Grãos</div>
  <div class="page-header-subtitle">
    Inteligência de mercado para soja, milho e trigo (grão e principais derivados), com dados oficiais
    do Comex Stat (MDIC).
  </div>
</div>
""", unsafe_allow_html=True)

# --- Limpar filtros ---
FILTER_KEYS = ["flt_fluxo", "flt_complexo", "flt_produto", "flt_anos", "flt_metrica",
               "flt_taxa_cambio", "flt_pais", "flt_estado", "flt_topn", "flt_apresentacao"]

col_limpar, col_atualizar, _ = st.columns([1, 1.3, 5])
with col_limpar:
    if st.button("🔄 Limpar filtros"):
        for k in FILTER_KEYS:
            st.session_state.pop(k, None)
        st.rerun()
with col_atualizar:
    if st.button("📡 Forçar atualização dos dados", help=f"Ignora o cache de {CACHE_TTL_DIAS_TEXTO} e busca de novo no Comex Stat agora."):
        st.cache_data.clear()
        st.session_state.pop("df_historico_export", None)
        st.session_state.pop("df_historico_import", None)
        st.rerun()

# --- Filtros ---
with st.container(border=True):
    r1c1, r1c2, r1c3, r1c4 = st.columns([1, 1, 1.3, 1.6])
    with r1c1:
        flow_label = st.selectbox("Fluxo", ["Exportação", "Importação"], key="flt_fluxo")
        flow = "export" if flow_label == "Exportação" else "import"
    with r1c2:
        complexo_sel = st.selectbox("Complexo", COMPLEXOS, key="flt_complexo")
    with r1c3:
        opcoes_produto = ["Todos os produtos do complexo"] + PRODUTOS_POR_COMPLEXO[complexo_sel]
        produto_sel = st.selectbox("Produto", opcoes_produto, key="flt_produto")
    with r1c4:
        ano_atual = date.today().year
        anos = st.multiselect(
            "Ano (comparar)", options=list(range(2015, ano_atual + 1)),
            default=[ano_atual - 1, ano_atual], key="flt_anos",
        )

    r2c1, r2c2, r2c3, r2c4, r2c5, r2c6 = st.columns([1.2, 1, 1, 1, 0.8, 1.1])
    with r2c1:
        metrica_sel = st.selectbox("Métrica", ["Toneladas", "US$ FOB", "R$ estimado"], key="flt_metrica")
    with r2c2:
        taxa_cambio = 5.30
        if metrica_sel == "R$ estimado":
            taxa_cambio = st.number_input("Taxa de câmbio (R$/US$)", min_value=0.10, max_value=50.0,
                                            value=5.30, step=0.05, key="flt_taxa_cambio")
    with r2c5:
        top_n = st.slider("Top N", min_value=5, max_value=30, value=15, key="flt_topn")
    with r2c6:
        st.markdown('<div style="height:26px;"></div>', unsafe_allow_html=True)
        modo_apresentacao = st.toggle("Modo apresentação", key="flt_apresentacao",
                                        help="Gráficos maiores na tela e PNG exportado numa proporção melhor para redes sociais.")

if not anos:
    st.warning("Selecione ao menos um ano para carregar os dados.")
    st.stop()
if len(anos) > 5:
    st.caption(f"⏳ {len(anos)} anos selecionados — a primeira busca faz uma chamada por ano; buscas seguintes usam cache.")

anos_baseline = [max(anos) - 3, max(anos) - 2, max(anos) - 1]
anos_a_buscar = sorted(set(anos) | set(anos_baseline))

# --- Busca (dados isolados por fluxo - nunca reutiliza export ao trocar p/ import) ---
try:
    df_raw = buscar_dados_multi_ano(flow, anos_a_buscar)
except ComexStatError as e:
    st.error(f"⚠️ {e}")
    st.stop()

if df_raw.empty:
    st.info("Nenhum dado retornado para os filtros selecionados.")
    st.stop()

config_metrica = obter_config_metrica(metrica_sel, taxa_cambio)
df_raw = aplicar_metrica(df_raw, config_metrica, taxa_cambio)
rotulos = rotulos_para_fluxo(flow)

df_complexo = df_raw[df_raw["complexo"] == complexo_sel].copy()
if produto_sel == "Todos os produtos do complexo":
    df_produto = df_complexo.copy()
    produto_label = f"{complexo_sel} (complexo)"
else:
    df_produto = df_complexo[df_complexo["produto"] == produto_sel].copy()
    produto_label = produto_sel

if df_produto.empty:
    st.info(f"Nenhum dado de {produto_label} para o(s) ano(s) selecionado(s).")
    st.stop()

# --- Filtros locais (país/estado) - aplicados no DataFrame já em memória, sem nova chamada de API ---
with st.container(border=True):
    fc1, fc2 = st.columns(2)
    with fc1:
        paises_disponiveis = sorted([p for p in df_produto["country"].dropna().unique() if p])
        paises_sel = st.multiselect(f"{rotulos.pais_label} (opcional)", options=paises_disponiveis, key="flt_pais")
    with fc2:
        estados_disponiveis = sorted([e for e in df_produto["state"].dropna().unique() if e])
        estados_sel = st.multiselect(f"{rotulos.estado_label} (opcional)", options=estados_disponiveis, key="flt_estado")

df_produto_f = df_produto.copy()
if paises_sel:
    df_produto_f = df_produto_f[df_produto_f["country"].isin(paises_sel)]
if estados_sel:
    df_produto_f = df_produto_f[df_produto_f["state"].isin(estados_sel)]

if df_produto_f.empty:
    st.info("Nenhum dado para essa combinação de filtros.")
    st.stop()

mes_corte = mes_corte_comparavel(df_produto_f, anos)
ano_recente = max(anos)
anos_anteriores = [a for a in anos if a != ano_recente]

st.markdown(f'<div class="data-status">📅 <b>{status_dados(df_produto_f, anos)}</b> · Fluxo: {flow_label} · '
            f'Produto: {produto_label} · Métrica: {metrica_sel}</div>', unsafe_allow_html=True)

tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs([
    "Visão Geral", "Sazonalidade e Ritmo", "Rotas Comerciais", "Preço e Receita", "Base Histórica", "Metodologia",
])

# --- ABA 1: VISAO GERAL ---
with tab1:
    acumulado_atual = acumulado_ytd(df_produto_f, ano_recente, mes_corte)
    ano_comparacao = max(anos_anteriores) if anos_anteriores else None
    acumulado_anterior = acumulado_ytd(df_produto_f, ano_comparacao, mes_corte) if ano_comparacao else None
    diff_abs, diff_pct = (calcular_variacao(acumulado_atual, acumulado_anterior)
                           if acumulado_anterior is not None else (None, None))

    media_hist_geral = calcular_media_historica_mensal(df_produto_f, anos_baseline, mes_corte=mes_corte)
    media_acumulada = media_hist_geral["media"].sum() if not media_hist_geral.empty else None
    diff_media_abs, diff_media_pct = (calcular_variacao(acumulado_atual, media_acumulada)
                                       if media_acumulada is not None else (None, None))

    sub_periodo_complexo = df_complexo[(df_complexo["year"] == ano_recente) & (df_complexo["monthNumber"] <= mes_corte)]
    total_complexo = sub_periodo_complexo["valor_metrica"].sum()
    participacao_no_complexo = (acumulado_atual / total_complexo * 100.0) if total_complexo > 0 else None

    sub_periodo = df_produto_f[(df_produto_f["year"] == ano_recente) & (df_produto_f["monthNumber"] <= mes_corte)]
    part_paises = calcular_participacao(sub_periodo, "country") if sub_periodo["country"].notna().any() else pd.Series(dtype=float)
    part_estados = calcular_participacao(sub_periodo, "state") if sub_periodo["state"].notna().any() else pd.Series(dtype=float)
    preco_medio = calcular_preco_medio_fob_ton(sub_periodo["metricFOB"].sum(), sub_periodo["metricKG"].sum())

    def _kpi_card(col, label, valor, sub=""):
        with col:
            st.markdown(f"""<div class="kpi-card"><div class="kpi-label">{label}</div>
                <div class="kpi-value">{valor}</div><div class="kpi-sub">{sub}</div></div>""", unsafe_allow_html=True)

    k1, k2, k3, k4, k5 = st.columns(5)
    _kpi_card(k1, f"{rotulos.acao} no período", formatar_por_metrica(acumulado_atual, config_metrica),
              f"até {MESES_PT[mes_corte-1]}/{ano_recente}")
    _kpi_card(k2, f"vs. {ano_comparacao or '—'}",
              formatar_percentual(diff_pct) if diff_pct is not None else "—",
              formatar_por_metrica(diff_abs, config_metrica) if diff_abs is not None else "sem ano de comparação")
    _kpi_card(k3, f"vs. média {min(anos_baseline)}–{max(anos_baseline)}",
              formatar_percentual(diff_media_pct) if diff_media_pct is not None else "—",
              formatar_por_metrica(diff_media_abs, config_metrica) if diff_media_abs is not None else "sem histórico")
    _kpi_card(k4, f"Participação no complexo {complexo_sel}",
              formatar_percentual(participacao_no_complexo) if participacao_no_complexo is not None else "—", "")
    _kpi_card(k5, "Preço médio FOB", f"US$ {formatar_numero_br(preco_medio, 0)}/t" if preco_medio else "—",
               "sempre em US$/t, independente da métrica")

    k6, k7, k8, k9, k10 = st.columns(5)
    _kpi_card(k6, "Principal país", part_paises.index[0] if not part_paises.empty else "—",
              formatar_percentual(part_paises.iloc[0]) if not part_paises.empty else "sem detalhamento")
    _kpi_card(k7, "Principal estado", part_estados.index[0] if not part_estados.empty else "—",
              formatar_percentual(part_estados.iloc[0]) if not part_estados.empty else "sem detalhamento")
    _kpi_card(k8, "Unidade aduaneira principal", "—", "dimensão não confirmada nesta versão")
    _kpi_card(k9, "Anos comparados", str(len(anos)), ", ".join(str(a) for a in sorted(anos)))
    _kpi_card(k10, "Último mês disponível", MESES_PT[mes_corte - 1], str(ano_recente))

    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown("**Leitura do período**")
    for frase in gerar_insights(df_produto_f, df_complexo, anos, anos_baseline, mes_corte, config_metrica, rotulos, produto_label):
        st.markdown(f'<div class="insight-box">{frase}</div>', unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)
    with st.container(border=True):
        renderizar_grafico(
            grafico_sazonalidade(df_produto_f, anos, anos_baseline, config_metrica, rotulos, produto_label),
            f"agrobasis_{flow}_{produto_label}_sazonalidade_{ano_recente}", 430, modo_apresentacao,
        )
    with st.container(border=True):
        renderizar_grafico(
            grafico_acumulado(df_produto_f, anos, anos_baseline, mes_corte, config_metrica, rotulos, produto_label),
            f"agrobasis_{flow}_{produto_label}_acumulado_{ano_recente}", 420, modo_apresentacao,
        )

    st.markdown("**Tabela mensal comparativa**")
    linhas = []
    for m in range(1, 13):
        linha = {"Mês": MESES_PT[m - 1]}
        v_atual = df_produto_f[(df_produto_f["year"] == ano_recente) & (df_produto_f["monthNumber"] == m)]["valor_metrica"].sum()
        disponivel_atual = m <= ultimo_mes_disponivel(df_produto_f, ano_recente)
        linha[str(ano_recente)] = v_atual if disponivel_atual else None
        if ano_comparacao:
            disponivel_ant = m <= ultimo_mes_disponivel(df_produto_f, ano_comparacao)
            v_ant = df_produto_f[(df_produto_f["year"] == ano_comparacao) & (df_produto_f["monthNumber"] == m)]["valor_metrica"].sum()
            linha[str(ano_comparacao)] = v_ant if disponivel_ant else None
            if disponivel_atual and disponivel_ant:
                d_abs, d_pct = calcular_variacao(v_atual, v_ant)
                linha["Dif. absoluta"] = d_abs
                linha["Var. %"] = d_pct
        media_mes = media_hist_geral[media_hist_geral["monthNumber"] == m]["media"]
        if not media_mes.empty and disponivel_atual:
            linha["Média histórica"] = media_mes.iloc[0]
            linha["Dif. vs média"] = v_atual - media_mes.iloc[0]
        linhas.append(linha)
    tabela_mensal = pd.DataFrame(linhas).set_index("Mês")
    st.dataframe(tabela_mensal.style.format(lambda v: formatar_numero_br(v, 1) if isinstance(v, (int, float)) else v, na_rep="—"),
                 width="stretch")

# --- ABA 2: SAZONALIDADE E RITMO ---
with tab2:
    renderizar_grafico(
        grafico_sazonalidade(df_produto_f, anos, anos_baseline, config_metrica, rotulos, produto_label),
        f"agrobasis_{flow}_{produto_label}_sazonalidade2_{ano_recente}", 430, modo_apresentacao,
    )
    renderizar_grafico(
        grafico_acumulado(df_produto_f, anos, anos_baseline, mes_corte, config_metrica, rotulos, produto_label),
        f"agrobasis_{flow}_{produto_label}_acumulado2_{ano_recente}", 420, modo_apresentacao,
    )

    st.markdown(f"**Índice sazonal — {ano_recente}** (1,0 = mês típico do ano; > 1,0 = acima do padrão do próprio ano)")
    df_ano_recente = df_produto_f[df_produto_f["year"] == ano_recente]
    indice = calcular_indice_sazonal(df_ano_recente)
    if indice.empty:
        st.caption("Sem dados suficientes para calcular o índice sazonal.")
    else:
        fig_idx = go.Figure(go.Bar(
            x=[MESES_PT[int(m) - 1] for m in indice.index], y=indice.values,
            marker_color=[VERDE_PRINCIPAL if v >= 1 else CINZA_NEUTRO for v in indice.values],
        ))
        fig_idx.add_hline(y=1.0, line_dash="dot", line_color=DOURADO)
        fig_idx.update_layout(
            template="plotly_white", margin=dict(l=10, r=10, t=55, b=55),
            title=dict(text=_titulo_com_produto(f"Índice sazonal ({ano_recente})", produto_label), x=0.5, xanchor="center"),
        )
        _fonte_rodape(fig_idx, config_metrica.fonte_nota, y=-0.045)
        renderizar_grafico(fig_idx, f"agrobasis_{flow}_{produto_label}_indice_sazonal_{ano_recente}", 320, modo_apresentacao)

    st.markdown(f"**Desvio contra o padrão histórico ({min(anos_baseline)}–{max(anos_baseline)}), por mês de {ano_recente}**")
    linhas_z = []
    for m in range(1, mes_corte + 1):
        valor_mes = df_ano_recente[df_ano_recente["monthNumber"] == m]["valor_metrica"].sum()
        historico_mes = df_produto_f[(df_produto_f["year"].isin(anos_baseline)) & (df_produto_f["monthNumber"] == m)] \
            .groupby("year")["valor_metrica"].sum()
        z = calcular_zscore_mensal(valor_mes, historico_mes)
        linhas_z.append({"Mês": MESES_PT[m - 1], "Valor": valor_mes, "Z-score": z, "Leitura": interpretar_zscore(z)})
    st.dataframe(pd.DataFrame(linhas_z).set_index("Mês"), width="stretch")

    ultimos_3_meses = list(range(max(1, mes_corte - 2), mes_corte + 1))
    ritmo_atual = df_ano_recente[df_ano_recente["monthNumber"].isin(ultimos_3_meses)]["valor_metrica"].sum()
    if ano_comparacao:
        ritmo_anterior = df_produto_f[(df_produto_f["year"] == ano_comparacao) & (df_produto_f["monthNumber"].isin(ultimos_3_meses))]["valor_metrica"].sum()
        _, ritmo_pct = calcular_variacao(ritmo_atual, ritmo_anterior)
        st.caption(f"Ritmo dos últimos 3 meses disponíveis ({', '.join(MESES_PT[m-1] for m in ultimos_3_meses)}): "
                   f"{formatar_por_metrica(ritmo_atual, config_metrica)}, "
                   f"{formatar_percentual(abs(ritmo_pct)) if ritmo_pct is not None else '—'} "
                   f"{'acima' if (ritmo_pct or 0) >= 0 else 'abaixo'} do mesmo trecho de {ano_comparacao}.")

# --- ABA 3: ROTAS COMERCIAIS ---
with tab3:
    st.caption(
        "As dimensões disponíveis nesta consulta são estado e país. Unidade aduaneira/porto não foi "
        "confirmada nesta versão da API — ver aba Metodologia."
    )
    if df_produto_f["state"].notna().any() and df_produto_f["country"].notna().any():
        df_ano_sankey = df_produto_f[df_produto_f["year"] == ano_recente]
        fig_sankey = grafico_sankey_estado_pais(df_ano_sankey, top_estados=min(top_n, 12), top_paises=min(top_n, 12),
                                                  config=config_metrica, rotulos=rotulos, produto_label=produto_label)
        if fig_sankey is not None:
            renderizar_grafico(fig_sankey, f"agrobasis_{flow}_{produto_label}_sankey_{ano_recente}", 480, modo_apresentacao)
        else:
            st.info("Sem dados de estado e país simultâneos para montar o fluxo.")
    else:
        st.warning("A API não retornou estado e/ou país para esta consulta.")

    rc1, rc2 = st.columns(2)
    with rc1:
        if df_produto_f["country"].notna().any():
            renderizar_grafico(
                grafico_ranking_multi_ano(df_produto_f, "country", anos, top_n, f"Ranking por {rotulos.pais_label.lower()}", config_metrica, produto_label),
                f"agrobasis_{flow}_{produto_label}_paises", 460, modo_apresentacao,
            )
        else:
            st.warning("Sem detalhamento por país nesta consulta.")
    with rc2:
        if df_produto_f["state"].notna().any():
            renderizar_grafico(
                grafico_ranking_multi_ano(df_produto_f, "state", anos, top_n, f"Ranking por {rotulos.estado_label.lower()}", config_metrica, produto_label),
                f"agrobasis_{flow}_{produto_label}_estados", 460, modo_apresentacao,
            )
        else:
            st.warning("Sem detalhamento por estado nesta consulta.")

    st.markdown(f"**Ranking acumulado (YTD) — comparação justa, mesmos meses em todos os anos, até {MESES_PT[mes_corte-1]}**")
    rc3, rc4 = st.columns(2)
    with rc3:
        if df_produto_f["country"].notna().any():
            renderizar_grafico(
                grafico_ranking_multi_ano(df_produto_f, "country", anos, top_n, f"Ranking por {rotulos.pais_label.lower()}",
                                           config_metrica, produto_label, mes_corte=mes_corte),
                f"agrobasis_{flow}_{produto_label}_paises_ytd_{ano_recente}", 460, modo_apresentacao,
            )
    with rc4:
        if df_produto_f["state"].notna().any():
            renderizar_grafico(
                grafico_ranking_multi_ano(df_produto_f, "state", anos, top_n, f"Ranking por {rotulos.estado_label.lower()}",
                                           config_metrica, produto_label, mes_corte=mes_corte),
                f"agrobasis_{flow}_{produto_label}_estados_ytd_{ano_recente}", 460, modo_apresentacao,
            )

    st.markdown(f"**Participação de mercado — {rotulos.pais_label.lower()}, {ano_recente} até {MESES_PT[mes_corte-1]}**")
    if df_produto_f["country"].notna().any():
        tab_paises = tabela_participacao_mercado(df_produto_f, "country", ano_recente, mes_corte, ano_anterior=ano_comparacao)
        colunas_exibir_part = {"valor": config_metrica.titulo_eixo, "participacao_pct": "Participação %",
                                "participacao_acumulada_pct": "Acumulado %"}
        if "variacao_pp" in tab_paises.columns:
            colunas_exibir_part["variacao_pp"] = f"Var. p.p. vs {ano_comparacao}"
        tab_exibir = tab_paises[list(colunas_exibir_part.keys())].rename(columns=colunas_exibir_part).head(top_n)
        formato_part = {v: (lambda x: formatar_numero_br(x, 0)) if v == config_metrica.titulo_eixo
                         else (lambda x: formatar_percentual(x) if not v.startswith("Var") else formatar_pontos_percentuais(x))
                         for v in tab_exibir.columns}
        st.dataframe(tab_exibir.style.format(formato_part), width="stretch")

        participacao_completa = calcular_participacao(
            df_produto_f[(df_produto_f["year"] == ano_recente) & (df_produto_f["monthNumber"] <= mes_corte)], "country"
        )
        hhi = calcular_hhi(participacao_completa)
        top3 = participacao_completa.head(3).sum() if not participacao_completa.empty else None
        top5 = participacao_completa.head(5).sum() if not participacao_completa.empty else None
        hc1, hc2, hc3 = st.columns(3)
        _kpi_card(hc1, "Concentração (HHI)", formatar_numero_br(hhi, 0) if hhi else "—", interpretar_hhi(hhi))
        _kpi_card(hc2, "Top 3 países", formatar_percentual(top3) if top3 is not None else "—", "do total do período")
        _kpi_card(hc3, "Top 5 países", formatar_percentual(top5) if top5 is not None else "—", "do total do período")
        st.caption("HHI = soma dos quadrados das participações % (0-10000). Abaixo de 1500: baixa concentração. "
                   "1500-2500: moderada. Acima de 2500: alta. Ver aba Metodologia.")
    else:
        st.warning("Sem detalhamento por país nesta consulta.")

    st.markdown("**Principais rotas (estado × país), período selecionado**")
    if df_produto_f["state"].notna().any() and df_produto_f["country"].notna().any():
        rotas = (
            df_produto_f[df_produto_f["monthNumber"] <= mes_corte]
            .groupby(["state", "country"])["valor_metrica"].sum()
            .sort_values(ascending=False).head(30).reset_index()
        )
        rotas.columns = [rotulos.estado_label, rotulos.pais_label, config_metrica.titulo_eixo]
        st.dataframe(rotas.style.format({config_metrica.titulo_eixo: lambda v: formatar_numero_br(v, 0)}), width="stretch", hide_index=True)

    st.caption(
        "Corredores logísticos (Santos, Paranaguá, Rio Grande, São Francisco do Sul, Arco Norte) dependem de "
        "classificação por unidade aduaneira/porto, não confirmada nesta versão — estrutura preparada, não ativada."
    )

# --- ABA 4: PRECO E RECEITA ---
with tab4:
    sub_atual = df_produto_f[(df_produto_f["year"] == ano_recente) & (df_produto_f["monthNumber"] <= mes_corte)]
    preco_atual_ton = calcular_preco_medio_fob_ton(sub_atual["metricFOB"].sum(), sub_atual["metricKG"].sum())

    pc1, pc2, pc3 = st.columns(3)
    _kpi_card(pc1, f"Valor FOB — {ano_recente}, até {MESES_PT[mes_corte-1]}", formatar_moeda(sub_atual["metricFOB"].sum()), "")
    _kpi_card(pc2, f"Volume — {ano_recente}, até {MESES_PT[mes_corte-1]}", formatar_toneladas(sub_atual["metricKG"].sum() / 1000.0), "")
    _kpi_card(pc3, "Preço médio FOB por tonelada", f"US$ {formatar_numero_br(preco_atual_ton, 0)}/t" if preco_atual_ton else "—", "")

    st.markdown(f"**Evolução mensal do preço médio FOB — {produto_label} (US$/t)**")
    linhas_preco = []
    for ano in sorted(anos):
        ultimo_mes_ano = ultimo_mes_disponivel(df_produto_f, ano)
        for m in range(1, ultimo_mes_ano + 1):
            sub_m = df_produto_f[(df_produto_f["year"] == ano) & (df_produto_f["monthNumber"] == m)]
            preco = calcular_preco_medio_fob_ton(sub_m["metricFOB"].sum(), sub_m["metricKG"].sum())
            linhas_preco.append({"ano": ano, "mes": m, "preco": preco})
    df_preco = pd.DataFrame(linhas_preco).dropna()
    if not df_preco.empty:
        cores_pr = cores_para_anos(sorted(anos))
        fig_preco = go.Figure()
        for ano in sorted(anos):
            sub = df_preco[df_preco["ano"] == ano]
            fig_preco.add_trace(go.Scatter(x=[MESES_PT[m-1] for m in sub["mes"]], y=sub["preco"],
                                            mode="lines+markers", name=str(ano), line=dict(color=cores_pr[ano], width=2.5)))
        fig_preco.update_layout(hovermode="x unified")
        _layout_com_legenda_abaixo(
            fig_preco, _titulo_com_produto("Preço médio FOB mensal (US$/t)", produto_label),
            ConfigMetrica(opcao="US$ FOB", coluna_origem="metricFOB", prefixo="US$ ", sufixo="", titulo_eixo="US$/t",
                          e_estimativa=False, fonte_nota="Fonte: Comex Stat/MDIC (preço FOB implícito)"),
        )
        renderizar_grafico(fig_preco, f"agrobasis_{flow}_{produto_label}_preco_medio_{ano_recente}", 380, modo_apresentacao)

    if ano_comparacao:
        st.markdown(f"**Por que o valor FOB mudou entre {ano_comparacao} e {ano_recente}? (até {MESES_PT[mes_corte-1]})**")
        sub_ant = df_produto_f[(df_produto_f["year"] == ano_comparacao) & (df_produto_f["monthNumber"] <= mes_corte)]
        fob_atual, kg_atual = sub_atual["metricFOB"].sum(), sub_atual["metricKG"].sum()
        fob_ant, kg_ant = sub_ant["metricFOB"].sum(), sub_ant["metricKG"].sum()
        preco_ant = calcular_preco_medio_fob_ton(fob_ant, kg_ant)

        st.caption(
            f"Comparação lado a lado: {ano_comparacao} teve {formatar_moeda(fob_ant)} em "
            f"{formatar_toneladas(kg_ant/1000.0)} (US$ {formatar_numero_br(preco_ant, 0) if preco_ant else '—'}/t). "
            f"{ano_recente} teve {formatar_moeda(fob_atual)} em {formatar_toneladas(kg_atual/1000.0)} "
            f"(US$ {formatar_numero_br(preco_atual_ton, 0) if preco_atual_ton else '—'}/t)."
        )

        if preco_atual_ton is not None and preco_ant is not None:
            efeito_volume = (kg_atual / 1000.0 - kg_ant / 1000.0) * preco_ant
            efeito_preco = (preco_atual_ton - preco_ant) * (kg_atual / 1000.0)
            residual = (fob_atual - fob_ant) - efeito_volume - efeito_preco
            st.caption(
                "Abaixo, a variação total do FOB é dividida em duas causas, sempre em dólares: quanto se deve "
                "a ter exportado/importado mais ou menos volume (efeito volume) e quanto se deve ao preço médio "
                "ter subido ou caído (efeito preço). O resíduo cobre a interação entre os dois efeitos e "
                "costuma ser pequeno."
            )
            dcol1, dcol2, dcol3, dcol4 = st.columns(4)
            _kpi_card(dcol1, "Variação total do FOB", formatar_moeda(fob_atual - fob_ant),
                      f"{ano_recente} vs {ano_comparacao}")
            _kpi_card(dcol2, "Efeito volume (em US$)", formatar_moeda(efeito_volume),
                      "parte da variação explicada pela mudança no volume")
            _kpi_card(dcol3, "Efeito preço (em US$)", formatar_moeda(efeito_preco),
                      "parte da variação explicada pela mudança no preço")
            _kpi_card(dcol4, "Resíduo / interação", formatar_moeda(residual), "geralmente pequeno")
        else:
            st.caption("Base insuficiente (preço não calculável em um dos períodos) para decompor volume e preço.")
    else:
        st.caption("Selecione mais de um ano para ver a decomposição preço × volume.")

    st.markdown("**Ranking de preço médio por país (com volume mínimo para evitar distorção)**")
    volume_min_ton = st.slider("Volume mínimo no período (toneladas) para entrar no ranking de preço",
                                 min_value=0, max_value=50000, value=1000, step=500, key="flt_volmin")
    if df_produto_f["country"].notna().any():
        agrup_pais = sub_atual.groupby("country").agg(fob=("metricFOB", "sum"), kg=("metricKG", "sum")).reset_index()
        agrup_pais["toneladas"] = agrup_pais["kg"] / 1000.0
        agrup_pais = agrup_pais[agrup_pais["toneladas"] >= volume_min_ton]
        agrup_pais["preco_ton"] = agrup_pais.apply(lambda r: calcular_preco_medio_fob_ton(r["fob"], r["kg"]), axis=1)
        agrup_pais = agrup_pais.dropna(subset=["preco_ton"]).sort_values("preco_ton", ascending=False).head(top_n)
        st.dataframe(
            agrup_pais[["country", "toneladas", "preco_ton"]].rename(
                columns={"country": rotulos.pais_label, "toneladas": "Toneladas", "preco_ton": "US$/t"}
            ).style.format({"Toneladas": lambda v: formatar_numero_br(v, 0), "US$/t": lambda v: formatar_numero_br(v, 0)}),
            width="stretch", hide_index=True,
        )
    else:
        st.warning("Sem detalhamento por país nesta consulta.")

# --- ABA 5: BASE HISTORICA ---
with tab5:
    st.markdown(
        "Tabela histórica ano a ano (todos os produtos do complexo selecionado). Consulta mais pesada "
        "(uma chamada por ano do período completo) — carrega sob demanda."
    )
    hc1, hc2 = st.columns([1, 1])
    with hc1:
        ano_inicio_hist = st.number_input("Buscar a partir de:", min_value=2015, max_value=ano_atual, value=2018, step=1)
    with hc2:
        carregar = st.button("🔄 Carregar histórico completo")

    chave_hist = f"df_historico_{flow}"  # isolado por fluxo - nao reutiliza export ao trocar p/ import
    if carregar:
        anos_historico = list(range(int(ano_inicio_hist), ano_atual + 1))
        try:
            df_hist_raw = buscar_dados_multi_ano(flow, anos_historico)
            st.session_state[chave_hist] = df_hist_raw
        except ComexStatError as e:
            st.error(f"⚠️ {e}")

    df_hist_raw = st.session_state.get(chave_hist, pd.DataFrame())

    if df_hist_raw.empty:
        st.info('Clique em "Carregar histórico completo" para montar a tabela anual.')
    else:
        df_hist = aplicar_metrica(df_hist_raw[df_hist_raw["complexo"] == complexo_sel], config_metrica, taxa_cambio)
        pivot_anual = df_hist.groupby(["year", "produto"])["valor_metrica"].sum().unstack(fill_value=0)
        st.markdown(f"**Totais anuais — {complexo_sel} ({config_metrica.titulo_eixo})**")
        st.dataframe(pivot_anual.style.format(lambda v: formatar_numero_br(v, 0)), width="stretch")

        anos_disp = sorted(df_hist["year"].unique().tolist(), reverse=True)
        ano_detalhe = st.selectbox("Detalhe mensal do ano:", options=anos_disp, key="ano_detalhe_hist")
        df_detalhe = df_hist[df_hist["year"] == ano_detalhe]
        pivot_mensal = df_detalhe.groupby(["monthNumber", "produto"])["valor_metrica"].sum().unstack(fill_value=0)
        pivot_mensal.index = [MESES_PT[m - 1] for m in pivot_mensal.index]
        st.markdown(f"**Detalhe mensal — {ano_detalhe}**")
        st.dataframe(pivot_mensal.style.format(lambda v: formatar_numero_br(v, 0)), width="stretch")

        agora = datetime.now().strftime("%Y-%m-%d %H:%M")
        nota_csv = (f"# AgroBasis - extraído em {agora} | fluxo={flow_label} | métrica={metrica_sel}"
                    + (f" | taxa_cambio={taxa_cambio}" if config_metrica.e_estimativa else ""))
        csv_bytes = (nota_csv + "\n" + df_hist_raw.to_csv(index=False)).encode("utf-8")
        st.download_button("⬇️ Baixar histórico completo (CSV)", data=csv_bytes,
                            file_name=f"agrobasis_historico_{flow}_{complexo_sel.lower()}.csv", mime="text/csv")

    st.markdown("**CSV do período filtrado (abas Visão Geral / Sazonalidade)**")
    colunas_export = ["year", "monthNumber", "complexo", "produto", "country", "state", "metricFOB", "metricKG", "valor_metrica"]
    colunas_export = [c for c in colunas_export if c in df_produto_f.columns]
    csv_filtrado = df_produto_f[colunas_export].to_csv(index=False).encode("utf-8")
    st.download_button("⬇️ Baixar CSV filtrado", data=csv_filtrado,
                        file_name=f"agrobasis_{flow}_{produto_label}_filtrado.csv", mime="text/csv")

# --- ABA 6: METODOLOGIA ---
with tab6:
    st.markdown(f"""
<div class="metodologia-item"><b>Fonte dos dados:</b> API oficial do Comex Stat / MDIC ({GENERAL_ENDPOINT}).</div>
<div class="metodologia-item"><b>Última consulta desta sessão:</b> {datetime.now().strftime('%d/%m/%Y %H:%M')}.</div>
<div class="metodologia-item"><b>Peso líquido:</b> metricKG retornado pela API, convertido para toneladas (÷1000). Exclui embalagens.</div>
<div class="metodologia-item"><b>Valor FOB:</b> metricFOB retornado pela API, em US$, valor no embarque, sem frete/seguro.</div>
<div class="metodologia-item"><b>Preço médio FOB por tonelada:</b> metricFOB ÷ (metricKG ÷ 1000), sempre em US$/t independentemente da métrica selecionada na tela.</div>
<div class="metodologia-item"><b>R$ estimado:</b> metricFOB × taxa de câmbio informada manualmente pelo usuário. NÃO é a taxa histórica de cada mês — o Comex Stat não fornece valor em reais. Estrutura preparada para futura integração da série mensal de PTAX do Banco Central, ainda não implementada.</div>
<div class="metodologia-item"><b>NCMs incluídos:</b> {len(NCM_TABLE)} códigos confirmados manualmente contra /tables/ncm, cobrindo os complexos Soja (grão, farelo, óleo), Milho (grão) e Trigo (grão, farinha, farelo). Lista completa na aba Base Histórica (download).</div>
<div class="metodologia-item"><b>Limitação de classificação:</b> "Outros Grãos" (arroz, sorgo, cevada, aveia) está estruturalmente previsto mas não ativado — os códigos NCM de 8 dígitos não foram confirmados nesta sessão.</div>
<div class="metodologia-item"><b>Unidade aduaneira / porto:</b> não incluída nesta versão — o nome exato do campo na API não foi validado ao vivo. As análises de rota usam Estado e País, que estão confirmados.</div>
<div class="metodologia-item"><b>Anos incompletos:</b> meses ainda não publicados pelo MDIC não aparecem na resposta da API e NUNCA são preenchidos com zero. Comparações entre anos são sempre truncadas no último mês disponível do ano mais recente selecionado (YTD justo).</div>
<div class="metodologia-item"><b>Média histórica:</b> média aritmética simples dos 3 anos completos imediatamente anteriores ao ano mais recente selecionado, mês a mês, truncada no mesmo mês de corte.</div>
<div class="metodologia-item"><b>Z-score:</b> (valor do mês − média histórica do mês) ÷ desvio-padrão histórico do mês. Não calculado com menos de 3 anos de amostra.</div>
<div class="metodologia-item"><b>HHI:</b> soma dos quadrados das participações percentuais de mercado (0–10000). Abaixo de 1500: baixa concentração. Entre 1500 e 2500: moderada. Acima de 2500: alta.</div>
<div class="metodologia-item"><b>Revisões:</b> os dados do Comex Stat podem sofrer revisão pelo MDIC após a publicação inicial.</div>
<div class="metodologia-item"><b>Cache:</b> consultas armazenadas em cache por até {CACHE_TTL_DIAS_TEXTO} nesta aplicação. O MDIC publica o dado consolidado uma vez por mês (calendário oficial em balanca.economia.gov.br/balanca/cronograma) — um cache mais longo evita buscar de novo o mesmo dado várias vezes por dia sem necessidade, sem perder atualização relevante.</div>
""", unsafe_allow_html=True)

st.markdown(f"""
<div style="text-align:right; font-family:'Sora',Arial,sans-serif; font-size:11px; color:#9a9a9a; margin-top:12px;">
  Fonte: Comex Stat / MDIC · Elaboração: AgroBasis · Consulta armazenada em cache por até {CACHE_TTL_DIAS_TEXTO}
</div>
""", unsafe_allow_html=True)
