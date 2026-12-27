"""Página de Registro de Pacientes — HypoCare"""

from pathlib import Path
import re

import streamlit as st
import sqlite3

from crear_base_datos import crear_tablas
from styles import (
    inject_css,
    encabezado_pagina,
    COLOR_TARJETA,
    COLOR_BORDE,
    COLOR_SECUNDARIO,
    COLOR_TEXTO_SECUNDARIO,
    COLOR_RIESGO_BAJO,
    COLOR_RIESGO_INTERMEDIO,
    COLOR_RIESGO_ALTO,
    FUENTE_DATOS,
    FUENTE_TITULOS,
)
from modelo_utils import entrenar_modelo, predecir_paciente, ETNIAS, RATIO_INGRESO_POBREZA

# Configuración de rutas
CARPETA_SCRIPT = Path(__file__).resolve().parent
CARPETA_PROYECTO = CARPETA_SCRIPT.parent
RUTA_DB = CARPETA_PROYECTO / "data" / "base_datos" / "hipotiroidismo.db"

VERSION_MODELO = "v4"

crear_tablas(RUTA_DB)


CAMPOS_FORMULARIO = [
    "campo_nombre", "campo_edad", "campo_ratio_ingreso", "campo_etnia",
    "campo_colesterol", "campo_hdl", "campo_ldl", "campo_imc", "campo_circunferencia",
    "campo_trigliceridos", "campo_glucosa", "campo_insulina", "campo_hba1c",
]


@st.cache_resource
def cargar_modelo():
    return entrenar_modelo()


def render():
    modelo, columnas_modelo = cargar_modelo()

    if st.session_state.pop("limpiar_registro", False):
        for campo in CAMPOS_FORMULARIO:
            st.session_state.pop(campo, None)

    inject_css()
    st.markdown(f"""
    <style>
        div[data-testid="stForm"] {{
            background-color: {COLOR_TARJETA};
            padding: 1.6rem 1.8rem;
            border-radius: 12px;
            border: 1px solid {COLOR_BORDE};
        }}
        div[data-testid="stForm"] h3 {{
            font-family: {FUENTE_DATOS};
            font-size: 12px !important;
            font-weight: 500;
            letter-spacing: .05em;
            text-transform: uppercase;
            color: {COLOR_TEXTO_SECUNDARIO};
            padding: 0 0 0.2rem 0;
            margin: 0.4rem 0 0 0;
        }}
        div[data-testid="stForm"] hr {{
            margin: 0.6rem 0;
            border-color: {COLOR_BORDE};
        }}
    </style>
    """ + encabezado_pagina(
        "Nuevo análisis",
        "Ingrese los indicadores clínicos, metabólicos y demográficos de la paciente para estimar su riesgo.",
    ), unsafe_allow_html=True)
    st.markdown("<div style='height:18px'></div>", unsafe_allow_html=True)

    with st.form("registro_paciente_form", clear_on_submit=False):
        st.subheader("Datos demográficos")

        nombre = st.text_input("Nombre (opcional)", key="campo_nombre")

        col1, col2 = st.columns(2)

        with col1:
            edad = st.number_input("Edad", min_value=18, max_value=49, step=1, key="campo_edad")

            ratio_ingreso_label = st.selectbox("Nivel de ingreso familiar", list(RATIO_INGRESO_POBREZA.keys()), key="campo_ratio_ingreso")

        with col2:
            etnia_label = st.selectbox("Etnia", list(ETNIAS.values()), key="campo_etnia")

        st.markdown("---")
        st.subheader("Indicadores metabólicos y clínicos")

        col3, col4 = st.columns(2)

        with col3:
            colesterol = st.number_input("Colesterol Total (mg/dL)", min_value=0.0, step=1.0, key="campo_colesterol")
            hdl = st.number_input("Colesterol HDL (mg/dL)", min_value=0.0, step=1.0, key="campo_hdl")
            ldl = st.number_input("Colesterol LDL (mg/dL)", min_value=0.0, step=1.0, key="campo_ldl")
            imc = st.number_input("IMC (Índice de Masa Corporal)", min_value=10.0, max_value=60.0, step=0.1, format="%.1f", key="campo_imc")
            circunferencia_cintura = st.number_input("Circunferencia de Cintura (cm)", min_value=0.0, step=0.1, format="%.1f", key="campo_circunferencia")

        with col4:
            trigliceridos = st.number_input("Triglicéridos (mg/dL)", min_value=0.0, step=1.0, key="campo_trigliceridos")
            glucosa = st.number_input("Glucosa (mg/dL)", min_value=0.0, step=1.0, key="campo_glucosa")
            insulina = st.number_input("Insulina (µU/mL)", min_value=0.0, step=0.1, format="%.1f", key="campo_insulina")
            hba1c = st.number_input("HbA1c (%)", min_value=0.0, step=0.1, format="%.1f", key="campo_hba1c")

        col_guardar, col_limpiar = st.columns(2)
        with col_guardar:
            submit_button = st.form_submit_button(label="Guardar y evaluar", type="primary", width="stretch")
        with col_limpiar:
            limpiar_button = st.form_submit_button(label="Limpiar formulario", width="stretch")

        faltantes = [
            etiqueta for etiqueta, valor in [
                ("colesterol total", colesterol), ("HDL", hdl), ("LDL", ldl),
                ("circunferencia de cintura", circunferencia_cintura), ("triglicéridos", trigliceridos),
                ("glucosa", glucosa), ("insulina", insulina), ("HbA1c", hba1c),
            ]
            if valor <= 0
        ]

        if submit_button and faltantes:
            st.error("Completa estos campos antes de evaluar: " + ", ".join(faltantes) + ".")

        if submit_button and not faltantes:
            # Preparar datos
            etnia_codigo = [codigo for codigo, texto in ETNIAS.items() if texto == etnia_label][0]
            ratio_ingreso_valor = RATIO_INGRESO_POBREZA[ratio_ingreso_label]

            datos_paciente = {
                "edad": edad,
                "etnia": etnia_codigo,
                "ratio_ingreso_pobreza": ratio_ingreso_valor,
                "glucosa": glucosa,
                "insulina": insulina,
                "hba1c": hba1c,
                "colesterol_total": colesterol,
                "hdl": hdl,
                "ldl": ldl,
                "trigliceridos": trigliceridos,
                "imc": imc,
                "circunferencia_cintura": circunferencia_cintura,
            }

            # Guardar en pacientes
            conexion = sqlite3.connect(RUTA_DB)
            cursor = conexion.cursor()
            cursor.execute("PRAGMA foreign_keys = ON;")

            cursor.execute("""
                INSERT INTO pacientes (
                    seqn, ciclo, nombre, edad, etnia, ratio_ingreso_pobreza,
                    glucosa, insulina, hba1c, colesterol_total, hdl, ldl,
                    trigliceridos, imc, circunferencia_cintura
                ) VALUES (NULL, NULL, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                nombre if nombre else None,
                edad, etnia_codigo, ratio_ingreso_valor,
                glucosa, insulina, hba1c, colesterol, hdl, ldl,
                trigliceridos, imc, circunferencia_cintura,
            ))
            id_paciente = cursor.lastrowid

            # Correr el modelo y guardar en predicciones
            probabilidad, clasificacion = predecir_paciente(datos_paciente, modelo, columnas_modelo)

            cursor.execute("""
                INSERT INTO predicciones (
                    id_paciente, probabilidad_riesgo, clasificacion, version_modelo
                ) VALUES (?, ?, ?, ?)
            """, (id_paciente, probabilidad, clasificacion, VERSION_MODELO))

            conexion.commit()
            conexion.close()

            # Mostrar resultado
            if probabilidad < 0.15:
                color, etiqueta = COLOR_RIESGO_BAJO, "Riesgo bajo"
                recomendacion = "No se identifican indicios relevantes de riesgo. Se recomienda seguimiento de rutina en próximos controles."
            elif probabilidad < 0.40:
                color, etiqueta = COLOR_RIESGO_INTERMEDIO, "Riesgo intermedio"
                recomendacion = "Se recomienda confirmar con una prueba de TSH y T4 libre y dar seguimiento médico según el resultado."
            else:
                color, etiqueta = COLOR_RIESGO_ALTO, "Riesgo elevado"
                recomendacion = "Se recomienda realizar cuanto antes una prueba de TSH y T4 libre, y remitir a evaluación endocrinológica."

            ancho = min(max(probabilidad, 0.0), 1.0) * 100
            st.markdown(re.sub(r"\s*\n\s*", " ", f"""
            <div style="margin-top:1rem; padding:22px 24px; border-radius:12px; background:{COLOR_SECUNDARIO}; color:#F5F6F3; display:flex; flex-direction:column; gap:12px;">
                <div style="display:flex; justify-content:space-between; gap:12px; flex-wrap:wrap; align-items:center;">
                    <span style="font-family:{FUENTE_DATOS}; font-size:12px; letter-spacing:.05em; text-transform:uppercase; color:#AEB9B4;">Resultado de la evaluación · PAC-{id_paciente:04d}</span>
                    <span class="hc-pill" style="background:{color}; color:#FFFFFF; font-weight:600;">{etiqueta}</span>
                </div>
                <div style="font-family:{FUENTE_TITULOS}; font-size:48px; font-weight:700; line-height:1;">{probabilidad:.0%}</div>
                <div style="position:relative; height:8px; border-radius:4px; background:#34433E;">
                    <div style="width:{ancho:.1f}%; height:100%; border-radius:4px; background:{color};"></div>
                    <div style="position:absolute; left:15%; top:-4px; width:2px; height:16px; background:#F59E6B;"></div>
                </div>
                <div style="font-size:13px; color:#AEB9B4;">Marca = umbral de decisión 0.15</div>
                <div style="font-size:15px; line-height:1.5; border-top:1px solid #34433E; padding-top:12px;">{recomendacion}</div>
            </div>
            """).strip(), unsafe_allow_html=True)

    if limpiar_button:
        st.session_state["limpiar_registro"] = True
        st.rerun()
