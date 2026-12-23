"""Beauty Meta Analytics — Prydwen-inspired Autonomous Streamlit Dashboard."""

from __future__ import annotations

import html
import sys
from pathlib import Path
from typing import Any

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit as st

SRC_DIR = Path(__file__).resolve().parent
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

import extract_beauty  # noqa: E402
import extract_trends  # noqa: E402

BASE_DIR = SRC_DIR.parent
DATA_DIR = BASE_DIR / "data"
PRODUCTS_CSV = DATA_DIR / "products_clean.csv"
TRENDS_CSV = DATA_DIR / "trends_patch_notes.csv"
FX_CSV = DATA_DIR / "exchange_rates.csv"

# ---------------------------------------------------------------------------
# Multi-language dictionary (PT-BR, EN, ES)
# ---------------------------------------------------------------------------
TRANSLATIONS: dict[str, dict[str, str]] = {
    "PT-BR": {
        "subtitle": "Inteligência competitiva de skincare no estilo Prydwen: Tier List de Ativos, Patch Notes & Build Comparator.",
        "lang_label": "🌐 Idioma / Language",
        "nav_title": "NAVEGAÇÃO",
        "nav_tier": "🏆 Tier List (Prydwen)",
        "nav_meta": "📊 Meta Report (Patch Notes)",
        "nav_comp": "⚔️ Build Comparator (1v1)",
        "nav_data": "⚙️ Central de Dados (Sem Terminal)",
        "status_header": "STATUS DO PIPELINE",
        "products_lbl": "Produtos",
        "trends_lbl": "Registros Trends",
        "fx_lbl": "Dias USD/BRL",
        "sync_all_btn": "🔄 Atualizar Tudo Agora",
        "sync_running": "Atualizando dados das APIs públicas...",
        "sync_done": "Dados atualizados com sucesso!",
        "auto_boot_msg": "Base inicial não encontrada. Executando coleta automática das APIs...",
        "tier_title": "TIER LIST DE ATIVOS SKINCARE",
        "tier_caption": "Classificação estilo Prydwen baseada na presença real nas fórmulas da Open Beauty Facts.",
        "brand_filter": "Filtrar por marca (vazio = todas):",
        "products_analyzed": "Analisando **{n}** produtos únicos com ingredientes mapeados.",
        "no_products": "Nenhum produto encontrado para o filtro selecionado.",
        "role_treatment": "RENOVAÇÃO & ESFOLIAÇÃO",
        "role_barrier": "HIDRATAÇÃO & BARREIRA",
        "role_control": "ILUMINAÇÃO & CONTROLE",
        "chart_toggle": "Mostrar gráfico detalhado e tabela",
        "meta_title": "PATCH NOTES DO MERCADO (ÚLTIMOS 90 DIAS)",
        "meta_caption": "Média dos últimos 14 dias vs. 14 dias anteriores: BUFF (≥ +10%), NERF (≤ -10%), STABLE (-10% a +10%).",
        "top_buff": "🟢 Maior BUFF (Em Alta)",
        "top_nerf": "🔴 Maior NERF (Em Queda)",
        "usd_now": "💵 Dólar Atual (USD/BRL)",
        "vs_prev_day": "vs. dia anterior",
        "select_kw_chart": "Selecione os termos para o gráfico:",
        "chart_title": "Interesse de Busca (Google Trends) vs. Câmbio (USD/BRL)",
        "axis_date": "Data",
        "axis_interest": "Interesse de Busca (0–100)",
        "axis_fx": "Cotação USD/BRL (R$)",
        "patch_summary": "Resumo dos Patch Notes",
        "comp_title": "BUILD COMPARATOR — DUELO DE FÓRMULAS (1v1)",
        "comp_caption": "Compare dois produtos lado a lado: marca, poder de ativos e composição INCI.",
        "build_a": "Build A (Produto 1)",
        "build_b": "Build B (Produto 2)",
        "power_score": "Ativos Mapeados (Power Score)",
        "brand": "Marca",
        "categories": "Categorias",
        "equipped_actives": "Ativos Equipados",
        "no_actives": "Nenhum dos 8 ativos-chave mapeados nesta fórmula.",
        "view_inci": "Ver lista completa de ingredientes (INCI)",
        "matrix_title": "Matriz Comparativa de Ativos",
        "data_title": "CENTRAL DE DADOS AUTÔNOMA",
        "data_caption": "Personalize os termos de busca e atualize os dados com um clique — sem usar o terminal.",
        "trends_box": "📈 Configurar Google Trends",
        "trends_kw_input": "Termos de busca (separados por vírgula, máx. 5):",
        "trends_geo_input": "Região (Geo):",
        "trends_tf_input": "Período:",
        "trends_btn": "🚀 Buscar Tendências & Câmbio",
        "beauty_box": "🧴 Configurar Open Beauty Facts",
        "beauty_terms_input": "Categorias/termos de produtos (separados por vírgula):",
        "beauty_limit_input": "Produtos por termo:",
        "beauty_btn": "🚀 Atualizar Catálogo de Produtos",
    },
    "EN": {
        "subtitle": "Prydwen-style skincare competitive intelligence: Active Tier List, Patch Notes & Build Comparator.",
        "lang_label": "🌐 Language / Idioma",
        "nav_title": "NAVIGATION",
        "nav_tier": "🏆 Tier List (Prydwen)",
        "nav_meta": "📊 Meta Report (Patch Notes)",
        "nav_comp": "⚔️ Build Comparator (1v1)",
        "nav_data": "⚙️ Data Control (No Terminal)",
        "status_header": "PIPELINE STATUS",
        "products_lbl": "Products",
        "trends_lbl": "Trends Rows",
        "fx_lbl": "USD/BRL Days",
        "sync_all_btn": "🔄 Sync All Data Now",
        "sync_running": "Fetching fresh data from public APIs...",
        "sync_done": "Data synced successfully!",
        "auto_boot_msg": "Initial dataset missing. Running automatic API bootstrap...",
        "tier_title": "SKINCARE ACTIVES TIER LIST",
        "tier_caption": "Prydwen-style ranking based on real formula prevalence in Open Beauty Facts.",
        "brand_filter": "Filter by brand (empty = all):",
        "products_analyzed": "Analyzing **{n}** unique products with mapped ingredients.",
        "no_products": "No products found for the selected filter.",
        "role_treatment": "RENEWAL & EXFOLIATION",
        "role_barrier": "HYDRATION & BARRIER",
        "role_control": "BRIGHTENING & CONTROL",
        "chart_toggle": "Show detailed bar chart & table",
        "meta_title": "MARKET PATCH NOTES (LAST 90 DAYS)",
        "meta_caption": "Last 14 days average vs. previous 14 days: BUFF (≥ +10%), NERF (≤ -10%), STABLE (-10% to +10%).",
        "top_buff": "🟢 Top BUFF (Rising)",
        "top_nerf": "🔴 Top NERF (Falling)",
        "usd_now": "💵 Current USD/BRL",
        "vs_prev_day": "vs. previous day",
        "select_kw_chart": "Select search terms for the chart:",
        "chart_title": "Search Interest (Google Trends) vs. Exchange Rate (USD/BRL)",
        "axis_date": "Date",
        "axis_interest": "Search Interest (0–100)",
        "axis_fx": "USD/BRL Rate (R$)",
        "patch_summary": "Patch Notes Summary",
        "comp_title": "BUILD COMPARATOR — FORMULA DUEL (1v1)",
        "comp_caption": "Compare two products side-by-side: brand, mapped actives power score, and INCI list.",
        "build_a": "Build A (Product 1)",
        "build_b": "Build B (Product 2)",
        "power_score": "Mapped Actives (Power Score)",
        "brand": "Brand",
        "categories": "Categories",
        "equipped_actives": "Equipped Actives",
        "no_actives": "None of the 8 key actives mapped in this formula.",
        "view_inci": "View full INCI ingredients list",
        "matrix_title": "Actives Comparison Matrix",
        "data_title": "AUTONOMOUS DATA CONTROL",
        "data_caption": "Customize search keywords and refresh datasets with one click — no terminal needed.",
        "trends_box": "📈 Configure Google Trends",
        "trends_kw_input": "Search keywords (comma-separated, max 5):",
        "trends_geo_input": "Region (Geo):",
        "trends_tf_input": "Timeframe:",
        "trends_btn": "🚀 Fetch Trends & FX",
        "beauty_box": "🧴 Configure Open Beauty Facts",
        "beauty_terms_input": "Product search terms (comma-separated):",
        "beauty_limit_input": "Products per term:",
        "beauty_btn": "🚀 Refresh Product Catalog",
    },
    "ES": {
        "subtitle": "Inteligencia competitiva de skincare estilo Prydwen: Tier List de Activos, Patch Notes & Build Comparator.",
        "lang_label": "🌐 Idioma / Language",
        "nav_title": "NAVEGACIÓN",
        "nav_tier": "🏆 Tier List (Prydwen)",
        "nav_meta": "📊 Meta Report (Patch Notes)",
        "nav_comp": "⚔️ Build Comparator (1v1)",
        "nav_data": "⚙️ Centro de Datos (Sin Terminal)",
        "status_header": "ESTADO DEL PIPELINE",
        "products_lbl": "Productos",
        "trends_lbl": "Registros Trends",
        "fx_lbl": "Días USD/BRL",
        "sync_all_btn": "🔄 Actualizar Todo Ahora",
        "sync_running": "Obteniendo datos de las APIs públicas...",
        "sync_done": "¡Datos actualizados con éxito!",
        "auto_boot_msg": "Base inicial no encontrada. Ejecutando carga automática...",
        "tier_title": "TIER LIST DE ACTIVOS SKINCARE",
        "tier_caption": "Clasificación estilo Prydwen basada en la presencia real en fórmulas de Open Beauty Facts.",
        "brand_filter": "Filtrar por marca (vacío = todas):",
        "products_analyzed": "Analizando **{n}** productos únicos con ingredientes mapeados.",
        "no_products": "Ningún producto encontrado para el filtro seleccionado.",
        "role_treatment": "RENOVACIÓN & EXFOLIACIÓN",
        "role_barrier": "HIDRATACIÓN & BARRERA",
        "role_control": "ILUMINACIÓN & CONTROL",
        "chart_toggle": "Mostrar gráfico detallado y tabla",
        "meta_title": "PATCH NOTES DEL MERCADO (ÚLTIMOS 90 DÍAS)",
        "meta_caption": "Promedio últimos 14 días vs. 14 días anteriores: BUFF (≥ +10%), NERF (≤ -10%), STABLE (-10% a +10%).",
        "top_buff": "🟢 Mayor BUFF (En Alza)",
        "top_nerf": "🔴 Mayor NERF (En Caída)",
        "usd_now": "💵 Dólar Actual (USD/BRL)",
        "vs_prev_day": "vs. día anterior",
        "select_kw_chart": "Selecciona los términos para el gráfico:",
        "chart_title": "Interés de Búsqueda (Google Trends) vs. Tipo de Cambio (USD/BRL)",
        "axis_date": "Fecha",
        "axis_interest": "Interés de Búsqueda (0–100)",
        "axis_fx": "Cotización USD/BRL (R$)",
        "patch_summary": "Resumen de Patch Notes",
        "comp_title": "BUILD COMPARATOR — DUELO DE FÓRMULAS (1v1)",
        "comp_caption": "Compara dos productos lado a lado: marca, puntaje de activos y composición INCI.",
        "build_a": "Build A (Producto 1)",
        "build_b": "Build B (Producto 2)",
        "power_score": "Activos Mapeados (Power Score)",
        "brand": "Marca",
        "categories": "Categorías",
        "equipped_actives": "Activos Equipados",
        "no_actives": "Ninguno de los 8 activos clave mapeados en esta fórmula.",
        "view_inci": "Ver lista completa de ingredientes (INCI)",
        "matrix_title": "Matriz Comparativa de Activos",
        "data_title": "CENTRO DE DATOS AUTÓNOMO",
        "data_caption": "Personaliza los términos de búsqueda y actualiza los datos con un clic — sin terminal.",
        "trends_box": "📈 Configurar Google Trends",
        "trends_kw_input": "Términos de búsqueda (separados por coma, máx. 5):",
        "trends_geo_input": "Región (Geo):",
        "trends_tf_input": "Período:",
        "trends_btn": "🚀 Buscar Tendencias & Cambio",
        "beauty_box": "🧴 Configurar Open Beauty Facts",
        "beauty_terms_input": "Términos de productos (separados por coma):",
        "beauty_limit_input": "Productos por término:",
        "beauty_btn": "🚀 Actualizar Catálogo",
    },
}

# Active metadata for Prydwen-style cards & roles
ACTIVES_META: dict[str, dict[str, Any]] = {
    "has_niacinamide": {
        "names": {"PT-BR": "Niacinamida", "EN": "Niacinamide", "ES": "Niacinamida"},
        "code": "B3",
        "role": "control",
        "color": "#a855f7",
        "tags": [("SEBUM CONTROL", "pos"), ("PORES", "pos")],
    },
    "has_retinol": {
        "names": {"PT-BR": "Retinol", "EN": "Retinol", "ES": "Retinol"},
        "code": "VA",
        "role": "treatment",
        "color": "#ef4444",
        "tags": [("ANTI-AGING", "pos"), ("SENSITIVITY", "neg")],
    },
    "has_hyaluronic": {
        "names": {"PT-BR": "Ác. Hialurônico", "EN": "Hyaluronic Acid", "ES": "Ác. Hialurónico"},
        "code": "HA",
        "role": "barrier",
        "color": "#38bdf8",
        "tags": [("HYDRATION", "pos"), ("ALL SKIN", "pos")],
    },
    "has_vitamin_c": {
        "names": {"PT-BR": "Vitamina C", "EN": "Vitamin C", "ES": "Vitamina C"},
        "code": "VC",
        "role": "control",
        "color": "#f59e0b",
        "tags": [("GLOW", "pos"), ("UNSTABLE pH", "neg")],
    },
    "has_salicylic": {
        "names": {"PT-BR": "Ác. Salicílico", "EN": "Salicylic Acid", "ES": "Ác. Salicílico"},
        "code": "BHA",
        "role": "treatment",
        "color": "#10b981",
        "tags": [("ACNE CLEAR", "pos"), ("DRYING", "neg")],
    },
    "has_glycolic": {
        "names": {"PT-BR": "Ác. Glicólico", "EN": "Glycolic Acid", "ES": "Ác. Glicólico"},
        "code": "AHA",
        "role": "treatment",
        "color": "#ec4899",
        "tags": [("EXFOLIANT", "pos"), ("SUN-SENSITIVE", "neg")],
    },
    "has_ceramide": {
        "names": {"PT-BR": "Ceramidas", "EN": "Ceramides", "ES": "Ceramidas"},
        "code": "CER",
        "role": "barrier",
        "color": "#22c55e",
        "tags": [("BARRIER REPAIR", "pos"), ("GENTLE", "pos")],
    },
    "has_peptide": {
        "names": {"PT-BR": "Peptídeos", "EN": "Peptides", "ES": "Péptidos"},
        "code": "PEP",
        "role": "barrier",
        "color": "#6366f1",
        "tags": [("FIRMNESS", "pos"), ("SYNERGY", "pos")],
    },
}

TIER_CONFIG = [
    ("T0", "#e05353", 25.0),
    ("T0.5", "#e67e22", 15.0),
    ("T1", "#eab308", 8.0),
    ("T2", "#3b82f6", 0.0),
]

st.set_page_config(
    page_title="Beauty Meta Analytics | Prydwen Mode",
    page_icon="🎮",
    layout="wide",
    initial_sidebar_state="expanded",
)

PRYDWEN_CSS = """
<style>
    .stApp {
        background-color: #15171e;
        color: #e2e8f0;
    }
    section[data-testid="stSidebar"] {
        background-color: #1a1d26;
        border-right: 1px solid #2b3040;
    }
    .prydwen-header {
        background: linear-gradient(90deg, #1f2330 0%, #261d3a 60%, #1a1d26 100%);
        border: 1px solid #33394d;
        border-left: 5px solid #e05353;
        border-radius: 8px;
        padding: 1rem 1.3rem;
        margin-bottom: 1.2rem;
    }
    .prydwen-header h1 {
        margin: 0;
        font-size: 1.75rem;
        font-weight: 800;
        letter-spacing: 0.5px;
        color: #ffffff;
    }
    .prydwen-header p {
        margin: 0.3rem 0 0 0;
        color: #94a3b8;
        font-size: 0.92rem;
    }
    .role-headers {
        display: grid;
        grid-template-columns: 76px 1fr 1fr 1fr;
        gap: 10px;
        margin-bottom: 8px;
    }
    .role-pill {
        background-color: #212531;
        border-bottom: 2px solid #3b82f6;
        padding: 8px 10px;
        text-align: center;
        font-weight: 700;
        font-size: 0.8rem;
        letter-spacing: 0.8px;
        color: #f1f5f9;
        border-radius: 4px 4px 0 0;
    }
    .role-pill.treatment { border-bottom-color: #ef4444; }
    .role-pill.barrier { border-bottom-color: #22c55e; }
    .role-pill.control { border-bottom-color: #eab308; }
    .tier-row {
        display: grid;
        grid-template-columns: 76px 1fr 1fr 1fr;
        gap: 10px;
        margin-bottom: 10px;
        background-color: #1b1e28;
        border: 1px solid #2b3040;
        border-radius: 6px;
        overflow: hidden;
    }
    .tier-badge-cell {
        display: flex;
        align-items: center;
        justify-content: center;
        font-size: 1.35rem;
        font-weight: 900;
        color: #111318;
        min-height: 110px;
    }
    .role-cell {
        padding: 10px;
        display: flex;
        flex-wrap: wrap;
        gap: 10px;
        align-items: flex-start;
        border-left: 1px solid #262a38;
    }
    .char-card {
        width: 102px;
        display: flex;
        flex-direction: column;
        align-items: center;
        text-align: center;
    }
    .char-portrait {
        width: 84px;
        height: 84px;
        border-radius: 8px;
        border: 2px solid #3f4659;
        background: linear-gradient(145deg, #252936, #181b24);
        position: relative;
        display: flex;
        flex-direction: column;
        align-items: center;
        justify-content: center;
        box-shadow: 0 4px 10px rgba(0, 0, 0, 0.35);
    }
    .char-code {
        font-size: 1.35rem;
        font-weight: 900;
        letter-spacing: 1px;
    }
    .char-name {
        font-size: 0.68rem;
        font-weight: 700;
        color: #e2e8f0;
        margin-top: 2px;
        line-height: 1.1;
        padding: 0 3px;
    }
    .char-pct-badge {
        position: absolute;
        bottom: 3px;
        right: 3px;
        background: #0f172a;
        color: #f8fafc;
        border: 1px solid #475569;
        border-radius: 4px;
        font-size: 0.64rem;
        font-weight: 800;
        padding: 1px 4px;
    }
    .char-tags {
        margin-top: 4px;
        font-size: 0.63rem;
        font-weight: 700;
        line-height: 1.2;
    }
    .tag-pos { color: #34d399; }
    .tag-neg { color: #f87171; }
</style>
"""
st.markdown(PRYDWEN_CSS, unsafe_allow_html=True)


@st.cache_data(ttl=300)
def load_csv(path: Path) -> pd.DataFrame:
    """Load a CSV file if it exists, otherwise return an empty DataFrame."""
    if not path.exists():
        return pd.DataFrame()
    return pd.read_csv(path, encoding="utf-8-sig")


def ensure_initial_data(t: dict[str, str]) -> None:
    """Automatically bootstrap datasets if any CSV is missing on first launch."""
    missing = not (PRODUCTS_CSV.exists() and TRENDS_CSV.exists() and FX_CSV.exists())
    if missing and not st.session_state.get("bootstrapped", False):
        st.session_state["bootstrapped"] = True
        with st.status(t["auto_boot_msg"], expanded=True) as status:
            if not PRODUCTS_CSV.exists():
                extract_beauty.run_etl()
            if not (TRENDS_CSV.exists() and FX_CSV.exists()):
                extract_trends.run_etl()
            load_csv.clear()
            status.update(label=t["sync_done"], state="complete", expanded=False)


def assign_prydwen_tier(pct: float) -> str:
    """Map ingredient prevalence % into Prydwen-style tier ranks."""
    for tier_name, _, threshold in TIER_CONFIG:
        if pct >= threshold:
            return tier_name
    return "T2"


def build_tier_card_html(item: dict[str, Any]) -> str:
    """Render one Prydwen-style square portrait card with tags."""
    tags_html = " ".join(
        f'<span class="{"tag-pos" if kind == "pos" else "tag-neg"}">{html.escape(tag)}</span>'
        for tag, kind in item["tags"]
    )
    return (
        f'<div class="char-card">'
        f'  <div class="char-portrait" style="border-color: {item["color"]};">'
        f'    <div class="char-code" style="color: {item["color"]};">{html.escape(item["code"])}</div>'
        f'    <div class="char-name">{html.escape(item["name"])}</div>'
        f'    <div class="char-pct-badge">{item["pct"]:.0f}%</div>'
        f'  </div>'
        f'  <div class="char-tags">{tags_html}</div>'
        f'</div>'
    )


def render_prydwen_tier_list(df_products: pd.DataFrame, lang: str, t: dict[str, str]) -> None:
    """Render Prydwen-style Tier List grid + optional detailed chart."""
    st.subheader(t["tier_title"])
    st.caption(t["tier_caption"])

    if df_products.empty:
        st.warning("No product data available.")
        return

    brands = sorted(df_products["brands"].dropna().unique().tolist())
    selected_brands = st.multiselect(t["brand_filter"], options=brands, default=[])
    df_filtered = df_products[df_products["brands"].isin(selected_brands)] if selected_brands else df_products

    total = len(df_filtered)
    st.markdown(t["products_analyzed"].format(n=total))
    if total == 0:
        st.info(t["no_products"])
        return

    items: list[dict[str, Any]] = []
    for col, meta in ACTIVES_META.items():
        if col in df_filtered.columns:
            count = int(df_filtered[col].astype(bool).sum())
            pct = round((count / total) * 100.0, 1)
            items.append(
                {
                    "col": col,
                    "name": meta["names"][lang],
                    "code": meta["code"],
                    "role": meta["role"],
                    "color": meta["color"],
                    "tags": meta["tags"],
                    "count": count,
                    "pct": pct,
                    "tier": assign_prydwen_tier(pct),
                }
            )

    # Role headers
    st.markdown(
        f"""
        <div class="role-headers">
            <div></div>
            <div class="role-pill treatment">⚔️ {html.escape(t["role_treatment"])}</div>
            <div class="role-pill barrier">🛡️ {html.escape(t["role_barrier"])}</div>
            <div class="role-pill control">✨ {html.escape(t["role_control"])}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # Tier rows (T0, T0.5, T1, T2)
    for tier_name, tier_color, _ in TIER_CONFIG:
        tier_items = [x for x in items if x["tier"] == tier_name]
        if not tier_items:
            continue
        treatment_cards = "".join(build_tier_card_html(x) for x in tier_items if x["role"] == "treatment")
        barrier_cards = "".join(build_tier_card_html(x) for x in tier_items if x["role"] == "barrier")
        control_cards = "".join(build_tier_card_html(x) for x in tier_items if x["role"] == "control")

        st.markdown(
            f"""
            <div class="tier-row">
                <div class="tier-badge-cell" style="background-color: {tier_color};">{tier_name}</div>
                <div class="role-cell">{treatment_cards}</div>
                <div class="role-cell">{barrier_cards}</div>
                <div class="role-cell">{control_cards}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    if st.checkbox(t["chart_toggle"], value=False):
        df_tier = pd.DataFrame(
            [
                {
                    "Ativo": x["name"],
                    "Tier": x["tier"],
                    "Produtos": x["count"],
                    "Presença (%)": x["pct"],
                }
                for x in items
            ]
        ).sort_values(by="Produtos", ascending=True)
        fig = px.bar(
            df_tier,
            x="Produtos",
            y="Ativo",
            color="Tier",
            orientation="h",
            text="Presença (%)",
            color_discrete_map={
                "T0": "#e05353",
                "T0.5": "#e67e22",
                "T1": "#eab308",
                "T2": "#3b82f6",
            },
        )
        fig.update_traces(texttemplate="%{text}%", textposition="outside")
        fig.update_layout(template="plotly_dark", paper_bgcolor="#15171e", plot_bgcolor="#1b1e28", height=400)
        st.plotly_chart(fig, use_container_width=True)
        st.dataframe(df_tier.sort_values("Produtos", ascending=False), use_container_width=True, hide_index=True)


def render_meta_report(df_trends: pd.DataFrame, df_fx: pd.DataFrame, t: dict[str, str]) -> None:
    """Render Meta Report (Patch Notes + USD/BRL correlation)."""
    st.subheader(t["meta_title"])
    st.caption(t["meta_caption"])

    col_buff, col_nerf, col_fx = st.columns(3)

    if not df_trends.empty:
        summary = (
            df_trends[["keyword", "patch_status", "variation_pct"]]
            .drop_duplicates(subset=["keyword"])
            .sort_values(by="variation_pct", ascending=False)
        )
        top_buff = summary.iloc[0]
        top_nerf = summary.iloc[-1]

        with col_buff:
            st.metric(
                label=t["top_buff"],
                value=top_buff["keyword"].title(),
                delta=f"{top_buff['variation_pct']:+.2f}% ({top_buff['patch_status']})",
            )
        with col_nerf:
            st.metric(
                label=t["top_nerf"],
                value=top_nerf["keyword"].title(),
                delta=f"{top_nerf['variation_pct']:+.2f}% ({top_nerf['patch_status']})",
            )
    else:
        summary = pd.DataFrame()

    if not df_fx.empty:
        df_fx_sorted = df_fx.sort_values("date")
        latest_fx = df_fx_sorted.iloc[-1]
        with col_fx:
            st.metric(
                label=f"{t['usd_now']} ({latest_fx['date']})",
                value=f"R$ {latest_fx['bid']:.4f}",
                delta=f"{latest_fx['pct_change']:+.2f}% {t['vs_prev_day']}",
                delta_color="inverse",
            )

    st.divider()

    if not df_trends.empty:
        keywords = sorted(df_trends["keyword"].unique().tolist())
        selected_keywords = st.multiselect(
            t["select_kw_chart"],
            options=keywords,
            default=keywords[:3] if len(keywords) >= 3 else keywords,
        )

        fig = make_subplots(specs=[[{"secondary_y": True}]])
        for kw in selected_keywords:
            sub = df_trends[df_trends["keyword"] == kw].sort_values("date")
            fig.add_trace(
                go.Scatter(x=sub["date"], y=sub["interest"], name=kw, mode="lines+markers", marker=dict(size=4)),
                secondary_y=False,
            )

        if not df_fx.empty:
            df_fx_sorted = df_fx.sort_values("date")
            fig.add_trace(
                go.Scatter(
                    x=df_fx_sorted["date"],
                    y=df_fx_sorted["bid"],
                    name="USD/BRL",
                    mode="lines",
                    line=dict(color="#f59e0b", width=2.5, dash="dot"),
                ),
                secondary_y=True,
            )

        fig.update_layout(
            title=t["chart_title"],
            template="plotly_dark",
            paper_bgcolor="#15171e",
            plot_bgcolor="#1b1e28",
            hovermode="x unified",
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
            height=450,
        )
        fig.update_xaxes(title_text=t["axis_date"])
        fig.update_yaxes(title_text=t["axis_interest"], secondary_y=False)
        fig.update_yaxes(title_text=t["axis_fx"], secondary_y=True)
        st.plotly_chart(fig, use_container_width=True)

        st.markdown(f"#### {t['patch_summary']}")
        st.dataframe(summary, use_container_width=True, hide_index=True)


def render_build_comparator(df_products: pd.DataFrame, lang: str, t: dict[str, str]) -> None:
    """Render Build Comparator (1v1 product comparison)."""
    st.subheader(t["comp_title"])
    st.caption(t["comp_caption"])

    if df_products.empty or len(df_products) < 2:
        st.warning("At least 2 products are required.")
        return

    df_comp = df_products.copy()
    df_comp["display_label"] = df_comp["product_name"] + " — [" + df_comp["brands"] + "]"
    options = df_comp["display_label"].tolist()

    col_sel1, col_sel2 = st.columns(2)
    with col_sel1:
        choice_a = st.selectbox(t["build_a"], options=options, index=0)
    with col_sel2:
        choice_b = st.selectbox(t["build_b"], options=options, index=min(1, len(options) - 1))

    prod_a = df_comp[df_comp["display_label"] == choice_a].iloc[0]
    prod_b = df_comp[df_comp["display_label"] == choice_b].iloc[0]

    col_a, col_b = st.columns(2)
    for col, prod, tag in [(col_a, prod_a, "🔵 BUILD A"), (col_b, prod_b, "🔴 BUILD B")]:
        with col:
            st.markdown(f"### {tag}: {prod['product_name']}")
            st.metric(t["power_score"], int(prod.get("actives_count", 0)))
            st.write(f"**{t['brand']}:** {prod['brands']}")
            st.write(f"**{t['categories']}:** {prod['categories']}")

            present = [
                meta["names"][lang]
                for flag, meta in ACTIVES_META.items()
                if bool(prod.get(flag, False))
            ]
            if present:
                st.success(f"**{t['equipped_actives']}:** " + " • ".join(present))
            else:
                st.info(t["no_actives"])

            with st.expander(t["view_inci"]):
                st.write(prod["ingredients_text"])

    st.divider()
    st.markdown(f"#### {t['matrix_title']}")
    matrix_rows = [
        {
            "Active": meta["names"][lang],
            "Build A": "✅" if bool(prod_a.get(flag, False)) else "❌",
            "Build B": "✅" if bool(prod_b.get(flag, False)) else "❌",
        }
        for flag, meta in ACTIVES_META.items()
    ]
    st.dataframe(pd.DataFrame(matrix_rows), use_container_width=True, hide_index=True)


def render_data_control(t: dict[str, str]) -> None:
    """Render autonomous Data Control center with interactive inputs & buttons."""
    st.subheader(t["data_title"])
    st.caption(t["data_caption"])

    col1, col2 = st.columns(2)

    with col1:
        st.markdown(f"### {t['trends_box']}")
        kw_str = st.text_input(
            t["trends_kw_input"],
            value="niacinamida, retinol, acido hialuronico, protetor solar com cor, vitamina c rosto",
        )
        geo = st.selectbox(t["trends_geo_input"], options=["BR", "US", "ES", ""], index=0)
        timeframe = st.selectbox(t["trends_tf_input"], options=["today 3-m", "today 1-m", "today 12-m"], index=0)
        if st.button(t["trends_btn"], use_container_width=True):
            kws = [k.strip() for k in kw_str.split(",") if k.strip()][:5]
            with st.spinner(t["sync_running"]):
                extract_trends.run_etl(keywords=kws, geo=geo, timeframe=timeframe)
                load_csv.clear()
            st.success(t["sync_done"])
            st.rerun()

    with col2:
        st.markdown(f"### {t['beauty_box']}")
        terms_str = st.text_input(
            t["beauty_terms_input"],
            value="skincare, serum, cream, cleanser",
        )
        page_size = st.slider(t["beauty_limit_input"], min_value=25, max_value=100, value=100, step=25)
        if st.button(t["beauty_btn"], use_container_width=True):
            terms = [term.strip() for term in terms_str.split(",") if term.strip()]
            with st.spinner(t["sync_running"]):
                extract_beauty.run_etl(custom_terms=terms, page_size=page_size)
                load_csv.clear()
            st.success(t["sync_done"])
            st.rerun()


def main() -> None:
    """Main Streamlit entrypoint."""
    with st.sidebar:
        lang = st.selectbox("🌐 Idioma / Language", options=["PT-BR", "EN", "ES"], index=0)
        t = TRANSLATIONS[lang]

    ensure_initial_data(t)

    df_products = load_csv(PRODUCTS_CSV)
    df_trends = load_csv(TRENDS_CSV)
    df_fx = load_csv(FX_CSV)

    with st.sidebar:
        st.markdown(f"**{t['nav_title']}**")
        page = st.radio(
            label=t["nav_title"],
            options=[t["nav_tier"], t["nav_meta"], t["nav_comp"], t["nav_data"]],
            label_visibility="collapsed",
        )
        st.divider()
        st.markdown(f"**{t['status_header']}**")
        st.write(f"📦 {t['products_lbl']}: **{len(df_products)}**")
        st.write(f"📈 {t['trends_lbl']}: **{len(df_trends)}**")
        st.write(f"💵 {t['fx_lbl']}: **{len(df_fx)}**")

        if st.button(t["sync_all_btn"], use_container_width=True):
            with st.spinner(t["sync_running"]):
                extract_beauty.run_etl()
                extract_trends.run_etl()
                load_csv.clear()
            st.success(t["sync_done"])
            st.rerun()

    st.markdown(
        f"""
        <div class="prydwen-header">
            <h1>🎮 BEAUTY META ANALYTICS</h1>
            <p>{html.escape(t["subtitle"])}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if page == t["nav_tier"]:
        render_prydwen_tier_list(df_products, lang, t)
    elif page == t["nav_meta"]:
        render_meta_report(df_trends, df_fx, t)
    elif page == t["nav_comp"]:
        render_build_comparator(df_products, lang, t)
    else:
        render_data_control(t)


if __name__ == "__main__":
    main()
