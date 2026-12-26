"""Paleta de colores y estilos globales de HypoCare"""

import re

import streamlit as st

# Paleta de colores
COLOR_PRINCIPAL = "#0F6E66"
COLOR_PRINCIPAL_OSCURO = "#0A4F49"
COLOR_SECUNDARIO = "#13201C"
COLOR_ACENTO = "#C2410C"
COLOR_FONDO = "#F5F6F3"
COLOR_TARJETA = "#FFFFFF"
COLOR_BORDE = "#E1E5DF"
COLOR_BORDE_CAMPO = "#B9C4BF"
COLOR_FONDO_CAMPO = "#F3F5F2"
COLOR_TEXTO_PRINCIPAL = "#13201C"
COLOR_TEXTO_SECUNDARIO = "#55625D"
COLOR_TEXTO_SUAVE = "#3C4A45"
COLOR_FONDO_VERDE = "#E3F1EF"
COLOR_FONDO_SUAVE = "#F0F3EF"
COLOR_FONDO_NARANJA = "#FDEBDD"
COLOR_TEXTO_NARANJA = "#8A2E08"
COLOR_FONDO_AMARILLO = "#FFF4D6"
COLOR_TEXTO_AMARILLO = "#7A5200"
COLOR_FONDO_LAVANDA = COLOR_FONDO_SUAVE

COLOR_RIESGO_BAJO = "#0F6E66"
COLOR_RIESGO_INTERMEDIO = "#A16207"
COLOR_RIESGO_ALTO = "#C2410C"
COLOR_INFO_PENDIENTE = "#55625D"

RIESGO_COLORES = {
    "bajo": COLOR_RIESGO_BAJO,
    "intermedio": COLOR_RIESGO_INTERMEDIO,
    "alto": COLOR_RIESGO_ALTO,
    "pendiente": COLOR_INFO_PENDIENTE,
}

FUENTE_TEXTO = "'IBM Plex Sans', 'Segoe UI', sans-serif"
FUENTE_TITULOS = "'Space Grotesk', 'Segoe UI', sans-serif"
FUENTE_DATOS = "'IBM Plex Mono', Consolas, monospace"

NOMBRE_APP = "HypoCare"
SUBTITULO_APP = "Apoyo inteligente para tu salud"


def inject_css():
    st.markdown(f"""
    <style>
        @import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500&family=IBM+Plex+Sans:wght@400;500;600;700&family=Space+Grotesk:wght@500;700&display=swap');

        html, body, .stApp, [class*="css"], .stMarkdown, button, input, select, textarea {{
            font-family: {FUENTE_TEXTO};
        }}

        .stApp {{
            background-color: {COLOR_FONDO};
            color: {COLOR_TEXTO_PRINCIPAL};
        }}

        [data-testid="stHeader"] {{
            background-color: transparent;
        }}

        div.block-container {{
            padding-top: 2.2rem !important;
            padding-bottom: 3rem !important;
            max-width: 1240px;
        }}

        h1, h2, h3, h4 {{
            color: {COLOR_TEXTO_PRINCIPAL};
            font-family: {FUENTE_TITULOS};
        }}

        /* Barra lateral */
        section[data-testid="stSidebar"] {{
            background-color: {COLOR_TARJETA};
            border-right: 1px solid {COLOR_BORDE};
        }}
        section[data-testid="stSidebar"] .stButton > button {{
            justify-content: flex-start;
            text-align: left;
            font-size: 0.92rem;
            border-radius: 8px;
            padding: 0.55rem 0.8rem;
            min-height: 0;
            box-shadow: none;
        }}
        section[data-testid="stSidebar"] .stButton > button > div,
        section[data-testid="stSidebar"] .stButton > button span {{
            width: 100%;
            justify-content: flex-start;
            text-align: left;
        }}
        section[data-testid="stSidebar"] .stButton > button p {{
            font-size: 0.92rem;
            text-align: left;
        }}
        section[data-testid="stSidebar"] button[kind="secondary"] {{
            background-color: transparent !important;
            color: {COLOR_TEXTO_SUAVE} !important;
            border: none !important;
            font-weight: 400;
        }}
        section[data-testid="stSidebar"] button[kind="secondary"]:hover {{
            background-color: {COLOR_FONDO_SUAVE} !important;
            color: {COLOR_TEXTO_PRINCIPAL} !important;
        }}
        section[data-testid="stSidebar"] button[kind="primary"] {{
            background-color: {COLOR_FONDO_VERDE} !important;
            color: {COLOR_PRINCIPAL_OSCURO} !important;
            font-weight: 600 !important;
            border: none !important;
        }}
        section[data-testid="stSidebar"] button[kind="primary"] p {{
            font-weight: 600;
        }}
        section[data-testid="stSidebar"] div[data-testid="stVerticalBlock"] {{
            gap: 0.35rem;
        }}

        /* Tarjetas */
        div[data-testid="stVerticalBlockBorderWrapper"],
        div[class*="st-key-tarjeta"] {{
            background-color: {COLOR_TARJETA};
            border: 1px solid {COLOR_BORDE} !important;
            border-radius: 12px !important;
            box-shadow: none;
        }}

        /* Botones generales */
        .stButton > button, .stFormSubmitButton > button, .stDownloadButton > button {{
            border-radius: 10px;
            font-weight: 500;
            box-shadow: none;
        }}
        .stButton > button[kind="primary"], .stFormSubmitButton > button[kind="primaryFormSubmit"] {{
            background-color: {COLOR_PRINCIPAL};
            color: #FFFFFF;
            border: none;
        }}
        .stButton > button[kind="primary"]:hover, .stFormSubmitButton > button[kind="primaryFormSubmit"]:hover {{
            background-color: {COLOR_PRINCIPAL_OSCURO};
            color: #FFFFFF;
        }}
        .stFormSubmitButton > button[kind="secondaryFormSubmit"] {{
            background-color: {COLOR_TARJETA};
            color: {COLOR_TEXTO_PRINCIPAL};
            border: 1px solid {COLOR_TEXTO_PRINCIPAL};
        }}
        .stFormSubmitButton > button[kind="secondaryFormSubmit"]:hover {{
            background-color: {COLOR_FONDO_SUAVE};
            color: {COLOR_TEXTO_PRINCIPAL};
            border-color: {COLOR_TEXTO_PRINCIPAL};
        }}
        .stDownloadButton > button {{
            background-color: transparent;
            border: none;
            color: {COLOR_PRINCIPAL};
            padding: 0;
            min-height: 0;
        }}
        .stDownloadButton > button:hover {{
            color: {COLOR_PRINCIPAL_OSCURO};
            background-color: transparent;
            text-decoration: underline;
        }}

        /* Campos */
        div[data-baseweb="input"],
        div[data-baseweb="base-input"],
        div[data-baseweb="textarea"],
        div[data-baseweb="select"] > div,
        [data-testid="stNumberInputContainer"] {{
            background-color: {COLOR_FONDO_CAMPO} !important;
            border-radius: 8px !important;
        }}
        div[data-baseweb="input"],
        div[data-baseweb="textarea"],
        div[data-baseweb="select"] > div,
        [data-testid="stNumberInputContainer"] {{
            border: 1px solid {COLOR_BORDE_CAMPO} !important;
        }}
        [data-testid="stNumberInputContainer"] div[data-baseweb="input"] {{
            border: none !important;
        }}
        div[data-baseweb="input"]:focus-within,
        div[data-baseweb="select"] > div:focus-within,
        [data-testid="stNumberInputContainer"]:focus-within {{
            border-color: {COLOR_PRINCIPAL} !important;
        }}
        div[data-baseweb="input"] input,
        div[data-baseweb="textarea"] textarea,
        [data-testid="stNumberInput"] button {{
            background-color: {COLOR_FONDO_CAMPO} !important;
        }}
        label, [data-testid="stWidgetLabel"] p {{
            color: {COLOR_TEXTO_PRINCIPAL} !important;
            font-size: 0.85rem !important;
        }}

        /* Componentes HypoCare */
        .hc-lbl {{
            font-family: {FUENTE_DATOS};
            font-size: 12px;
            letter-spacing: .05em;
            text-transform: uppercase;
            color: {COLOR_TEXTO_SECUNDARIO};
            margin: 0 0 10px 0;
        }}
        .hc-card {{
            background: {COLOR_TARJETA};
            border: 1px solid {COLOR_BORDE};
            border-radius: 12px;
            padding: 20px;
            margin-bottom: 1rem;
        }}
        .hc-titulo h1 {{
            margin: 0;
            padding: 0;
            font-family: {FUENTE_TITULOS};
            font-size: 32px;
            font-weight: 700;
            color: {COLOR_TEXTO_PRINCIPAL};
            line-height: 1.2;
        }}
        .hc-titulo p {{
            margin: 6px 0 0 0;
            color: {COLOR_TEXTO_SECUNDARIO};
            font-size: 15px;
        }}
        .hc-numero {{
            font-family: {FUENTE_TITULOS};
            font-size: clamp(24px, 2.3vw, 34px);
            white-space: nowrap;
            font-weight: 700;
            line-height: 1.15;
        }}
        .hc-pill {{
            display: inline-block;
            font-size: 12px;
            padding: 4px 9px;
            border-radius: 999px;
            white-space: nowrap;
        }}
        .hc-tabla {{
            width: 100%;
            border-collapse: separate;
            border-spacing: 0;
            font-size: 14px;
            color: {COLOR_TEXTO_PRINCIPAL};
        }}
        .hc-tabla, .hc-tabla tr {{
            border: none !important;
        }}
        .hc-tabla th, .hc-tabla td {{
            padding: 10px 12px;
            border: none !important;
            border-bottom: 1px solid {COLOR_BORDE} !important;
            background: transparent;
            text-align: left;
            vertical-align: middle;
        }}
        .hc-tabla thead th {{
            font-family: {FUENTE_DATOS};
            font-size: 12px;
            font-weight: 500;
            color: {COLOR_TEXTO_SECUNDARIO};
            text-transform: uppercase;
        }}
        .hc-tabla tbody tr:last-child th, .hc-tabla tbody tr:last-child td {{
            border-bottom: none !important;
        }}
        .hc-mono {{
            font-family: {FUENTE_DATOS};
        }}
    </style>
    """, unsafe_allow_html=True)


def encabezado_pagina(titulo, subtitulo=None):
    linea = f"<p>{subtitulo}</p>" if subtitulo else ""
    return f'<div class="hc-titulo"><h1>{titulo}</h1>{linea}</div>'


def kpi_card(titulo, valor, color_valor=None, detalle=None):
    color_valor = color_valor or COLOR_TEXTO_PRINCIPAL
    detalle = detalle or "&nbsp;"
    return re.sub(r"\s*\n\s*", " ", f"""
    <div class="hc-card" style="margin-bottom:0; height:172px; box-sizing:border-box;
                display:flex; flex-direction:column; gap:8px;">
        <div class="hc-lbl" style="margin:0; min-height:36px; line-height:18px;">{titulo}</div>
        <div class="hc-numero" style="color:{color_valor};">{valor}</div>
        <div style="font-size:13px; line-height:18px; min-height:36px; color:{COLOR_TEXTO_SECUNDARIO};">{detalle}</div>
    </div>
    """).strip()


def badge_riesgo(nivel):
    estilos = {
        "bajo": (COLOR_FONDO_VERDE, COLOR_PRINCIPAL_OSCURO, "Riesgo bajo"),
        "intermedio": (COLOR_FONDO_AMARILLO, COLOR_TEXTO_AMARILLO, "Riesgo intermedio"),
        "alto": (COLOR_FONDO_NARANJA, COLOR_TEXTO_NARANJA, "Riesgo elevado"),
        "pendiente": (COLOR_FONDO_SUAVE, COLOR_TEXTO_SUAVE, "Información pendiente"),
    }
    fondo, texto_color, texto = estilos.get(nivel, estilos["pendiente"])
    return f'<span class="hc-pill" style="background:{fondo}; color:{texto_color};">{texto}</span>'
