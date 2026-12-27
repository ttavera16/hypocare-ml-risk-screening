"""Ficha técnica del paciente — HypoCare"""

from html import escape
from pathlib import Path
import re
import sqlite3

import pandas as pd
import streamlit as st

from styles import (
    inject_css,
    encabezado_pagina,
    badge_riesgo,
    COLOR_BORDE,
    COLOR_SECUNDARIO,
    COLOR_TEXTO_PRINCIPAL,
    FUENTE_DATOS,
    FUENTE_TITULOS,
    COLOR_TEXTO_SECUNDARIO,
    COLOR_RIESGO_BAJO,
    COLOR_RIESGO_INTERMEDIO,
    COLOR_RIESGO_ALTO,
)
from modelo_utils import ETNIAS

# Configuración de rutas
CARPETA_SCRIPT = Path(__file__).resolve().parent
CARPETA_PROYECTO = CARPETA_SCRIPT.parent
RUTA_DB = CARPETA_PROYECTO / "data" / "base_datos" / "hipotiroidismo.db"

UMBRAL_DECISION = 0.15
BANDA_INTERMEDIO = 0.40

RANGOS_INGRESO = [
    (0.5, "Muy bajo"),
    (1.2, "Bajo"),
    (2.5, "Medio"),
    (4.0, "Alto"),
    (float("inf"), "Muy alto"),
]


# Acceso a datos
def obtener_datos_paciente(id_paciente: int) -> dict:
    conexion = sqlite3.connect(RUTA_DB)
    conexion.row_factory = sqlite3.Row
    try:
        fila = conexion.execute(
            """
            SELECT
                p.id_paciente, p.nombre, p.edad, p.etnia, p.ciclo,
                p.ratio_ingreso_pobreza, p.glucosa, p.insulina, p.hba1c,
                p.colesterol_total, p.hdl, p.ldl, p.trigliceridos,
                p.imc, p.circunferencia_cintura,
                pr.probabilidad_riesgo, pr.clasificacion, pr.fecha_evaluacion
            FROM pacientes p
            JOIN predicciones pr ON pr.id_paciente = p.id_paciente
            WHERE p.id_paciente = ?
            ORDER BY pr.id_prediccion DESC
            LIMIT 1
            """,
            (id_paciente,),
        ).fetchone()
    finally:
        conexion.close()

    return dict(fila) if fila else None


def etiqueta_ingreso(valor) -> str:
    if valor is None:
        return "Sin dato"
    for limite, etiqueta in RANGOS_INGRESO:
        if valor <= limite:
            return f"{etiqueta} ({valor:.2f})"
    return f"{valor:.2f}"


def clasificar_riesgo(probabilidad: float) -> tuple:
    if probabilidad < UMBRAL_DECISION:
        return "Riesgo bajo", COLOR_RIESGO_BAJO
    elif probabilidad < BANDA_INTERMEDIO:
        return "Riesgo intermedio", COLOR_RIESGO_INTERMEDIO
    else:
        return "Riesgo elevado", COLOR_RIESGO_ALTO


def generar_recomendaciones(etiqueta_riesgo: str) -> list:
    if etiqueta_riesgo == "Riesgo bajo":
        return [
            "No se requiere seguimiento adicional inmediato.",
            "Reevaluar en próximo control de rutina.",
        ]
    elif etiqueta_riesgo == "Riesgo intermedio":
        return [
            "Se recomienda confirmar con una prueba de TSH y T4 libre.",
            "Dar seguimiento médico según el resultado.",
        ]
    else:
        return [
            "Se recomienda evaluación clínica prioritaria.",
            "Confirmar cuanto antes con TSH y T4 libre.",
            "Remitir a evaluación endocrinológica.",
        ]


# Render
def _limpio(contenido):
    return re.sub(r"\s*\n\s*", " ", contenido).strip()


def _campos_html(campos):
    return "".join(
        f'<div><div style="font-size:12px; color:{COLOR_TEXTO_SECUNDARIO}; margin-bottom:2px;">{etiqueta}</div>'
        f'<div style="font-size:15px; font-weight:600; color:{COLOR_TEXTO_PRINCIPAL};">{valor}</div></div>'
        for etiqueta, valor in campos
    )


def _valor(numero, formato, unidad):
    if numero is None:
        return "Sin dato"
    return f"{numero:{formato}} {unidad}".strip()


def render():
    inject_css()

    st.markdown(
        encabezado_pagina(
            "Ficha técnica de la paciente",
            "Datos, indicadores y resultado del modelo para apoyar la decisión clínica.",
        ),
        unsafe_allow_html=True,
    )
    st.markdown("<div style='height:14px'></div>", unsafe_allow_html=True)

    col_busqueda, _ = st.columns([1, 3])
    with col_busqueda:
        id_paciente = st.number_input(
            "Buscar por ID de paciente", min_value=1, step=1, value=1,
        )

    datos = obtener_datos_paciente(int(id_paciente))

    if datos is None:
        st.warning(f"No se encontró ningún paciente con ID {int(id_paciente)}.")
        return

    probabilidad = datos["probabilidad_riesgo"]
    etiqueta_riesgo, color_riesgo = clasificar_riesgo(probabilidad)
    nivel = {"Riesgo bajo": "bajo", "Riesgo intermedio": "intermedio"}.get(etiqueta_riesgo, "alto")
    nombre_mostrar = escape(datos["nombre"]) if datos["nombre"] else "Paciente sin nombre"
    if datos["ciclo"]:
        detalle_registro = f"Registro NHANES {datos['ciclo']}"
    else:
        fecha = pd.to_datetime(datos["fecha_evaluacion"], errors="coerce")
        fecha_texto = fecha.strftime("%d/%m/%Y") if pd.notna(fecha) else "sin fecha"
        detalle_registro = f"Evaluada {fecha_texto} · Registro clínico"
    etnia_legible = ETNIAS.get(datos["etnia"], datos["etnia"] or "Sin dato")

    st.markdown(_limpio(f"""
    <div style="background:{COLOR_SECUNDARIO}; color:#F5F6F3; border-radius:12px; padding:22px 26px; margin:8px 0 16px 0;
                display:flex; justify-content:space-between; align-items:center; gap:16px; flex-wrap:wrap;">
        <div>
            <div style="font-family:{FUENTE_TITULOS}; font-size:28px; font-weight:700; line-height:1.2;">{nombre_mostrar}</div>
            <div style="font-family:{FUENTE_DATOS}; font-size:13px; color:#AEB9B4; margin-top:6px;">
                PAC-{datos['id_paciente']:04d} · {detalle_registro}
            </div>
        </div>
        {badge_riesgo(nivel)}
    </div>
    """), unsafe_allow_html=True)

    campos_personales = [
        ("Edad", f"{datos['edad']} años"),
        ("Etnia", etnia_legible),
        ("Nivel de ingreso familiar", etiqueta_ingreso(datos["ratio_ingreso_pobreza"])),
        ("IMC", _valor(datos["imc"], ".1f", "kg/m²")),
        ("Circunferencia de cintura", _valor(datos["circunferencia_cintura"], ".1f", "cm")),
    ]
    campos_metabolicos = [
        ("Glucosa", _valor(datos["glucosa"], ".0f", "mg/dL")),
        ("Insulina", _valor(datos["insulina"], ".1f", "µU/mL")),
        ("HbA1c", _valor(datos["hba1c"], ".1f", "%")),
        ("Colesterol total", _valor(datos["colesterol_total"], ".0f", "mg/dL")),
        ("Colesterol HDL", _valor(datos["hdl"], ".0f", "mg/dL")),
        ("Colesterol LDL", _valor(datos["ldl"], ".0f", "mg/dL")),
        ("Triglicéridos", _valor(datos["trigliceridos"], ".0f", "mg/dL")),
    ]

    col1, col2 = st.columns(2)
    with col1:
        st.markdown(_limpio(f"""
        <div class="hc-card" style="min-height:300px; box-sizing:border-box;">
            <div class="hc-lbl" style="margin-bottom:16px;">Datos personales</div>
            <div style="display:grid; grid-template-columns:repeat(2, minmax(0,1fr)); gap:16px;">{_campos_html(campos_personales)}</div>
        </div>
        """), unsafe_allow_html=True)
    with col2:
        st.markdown(_limpio(f"""
        <div class="hc-card" style="min-height:300px; box-sizing:border-box;">
            <div class="hc-lbl" style="margin-bottom:16px;">Indicadores metabólicos y clínicos</div>
            <div style="display:grid; grid-template-columns:repeat(2, minmax(0,1fr)); gap:16px;">{_campos_html(campos_metabolicos)}</div>
        </div>
        """), unsafe_allow_html=True)

    ancho = min(max(probabilidad, 0.0), 1.0) * 100
    recomendaciones = "".join(
        f'<li style="display:flex; gap:10px; align-items:flex-start;">'
        f'<span style="flex:none; width:8px; height:8px; border-radius:50%; background:{color_riesgo}; margin-top:7px;"></span>'
        f"<span>{rec}</span></li>"
        for rec in generar_recomendaciones(etiqueta_riesgo)
    )

    col_izq, col_der = st.columns([1, 2])
    with col_izq:
        st.markdown(_limpio(f"""
        <div class="hc-card" style="min-height:220px; box-sizing:border-box; display:flex; flex-direction:column; gap:12px;">
            <div class="hc-lbl" style="margin:0;">Probabilidad estimada</div>
            <div style="font-family:{FUENTE_TITULOS}; font-size:46px; font-weight:700; line-height:1; color:{color_riesgo};">{probabilidad:.0%}</div>
            <div style="position:relative; height:8px; border-radius:4px; background:{COLOR_BORDE}; margin-top:6px;">
                <div style="width:{ancho:.1f}%; height:100%; border-radius:4px; background:{color_riesgo};"></div>
                <div style="position:absolute; left:{UMBRAL_DECISION * 100:.0f}%; top:-4px; width:2px; height:16px; background:{COLOR_TEXTO_PRINCIPAL};"></div>
                <div style="position:absolute; left:{BANDA_INTERMEDIO * 100:.0f}%; top:-4px; width:2px; height:16px; background:{COLOR_TEXTO_SECUNDARIO};"></div>
            </div>
            <div style="font-family:{FUENTE_DATOS}; font-size:12px; color:{COLOR_TEXTO_SECUNDARIO};">Marcas: umbral 0.15 · banda elevada 0.40</div>
        </div>
        """), unsafe_allow_html=True)
    with col_der:
        st.markdown(_limpio(f"""
        <div class="hc-card" style="min-height:220px; box-sizing:border-box;">
            <div class="hc-lbl" style="margin-bottom:14px;">Recomendaciones para el médico</div>
            <ul style="list-style:none; margin:0; padding:0; display:flex; flex-direction:column; gap:10px; font-size:15px; color:{COLOR_TEXTO_PRINCIPAL};">{recomendaciones}</ul>
        </div>
        """), unsafe_allow_html=True)

    st.markdown(
        f'<p style="color:{COLOR_TEXTO_SECUNDARIO}; font-size:12px; margin-top:4px;">'
        "Esta ficha es una herramienta de apoyo a la decisión clínica y no sustituye el juicio profesional del médico.</p>",
        unsafe_allow_html=True,
    )
