"""Punto de entrada de la aplicación HypoCare"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import streamlit as st

from sidebar import render_sidebar, render_pie_sidebar
from styles import NOMBRE_APP, inject_css
import tamizaje
import explorador
import registro
import paciente

st.set_page_config(page_title=f"{NOMBRE_APP} - Riesgo de Hipotiroidismo", layout="wide", page_icon="🩺")
inject_css()

PAGINAS_ACTIVAS = {
    "Panel de tamizaje": tamizaje.render,
    "Explorador NHANES": explorador.render,
    "Nuevo análisis": registro.render,
    "Ver paciente": paciente.render,
}

pagina_seleccionada = render_sidebar()

if pagina_seleccionada in PAGINAS_ACTIVAS:
    PAGINAS_ACTIVAS[pagina_seleccionada]()
else:
    tamizaje.render()

render_pie_sidebar()
