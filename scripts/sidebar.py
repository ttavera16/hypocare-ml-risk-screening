"""Barra lateral de navegación — HypoCare"""

import streamlit as st

from styles import (
    NOMBRE_APP,
    COLOR_PRINCIPAL,
    COLOR_TEXTO_PRINCIPAL,
    COLOR_TEXTO_SECUNDARIO,
    FUENTE_TITULOS,
)

PAGINAS_ACTIVAS = ["Panel de tamizaje", "Explorador NHANES", "Nuevo análisis", "Ver paciente"]


def render_sidebar():
    if "pagina_actual" not in st.session_state:
        st.session_state.pagina_actual = "Panel de tamizaje"

    with st.sidebar:
        st.markdown(f"""
            <div style="font-family:{FUENTE_TITULOS}; font-size:24px; font-weight:700;
                        color:{COLOR_TEXTO_PRINCIPAL}; padding:0 4px 18px 4px;">
                {NOMBRE_APP[:4]}<span style="color:{COLOR_PRINCIPAL};">{NOMBRE_APP[4:]}</span>
            </div>
        """, unsafe_allow_html=True)

        for pagina in PAGINAS_ACTIVAS:
            es_activa = st.session_state.pagina_actual == pagina
            if st.button(
                pagina, key=f"nav_{pagina}", width="stretch",
                type="primary" if es_activa else "secondary",
            ):
                st.session_state.pagina_actual = pagina
                st.rerun()

    return st.session_state.pagina_actual


def render_pie_sidebar():
    with st.sidebar:
        st.markdown(f"""
            <div style="margin-top:28px; padding:0 4px; font-size:12px; line-height:1.5;
                        color:{COLOR_TEXTO_SECUNDARIO};">
                Herramienta de apoyo. No sustituye el juicio clínico.
            </div>
        """, unsafe_allow_html=True)


def titulo_filtros():
    with st.sidebar:
        st.markdown(
            '<div class="hc-lbl" style="margin:22px 4px 4px 4px;">Filtros</div>',
            unsafe_allow_html=True,
        )
