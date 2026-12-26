"""Explorador NHANES — HypoCare"""

from pathlib import Path
import re

import pandas as pd
import streamlit as st

from sidebar import titulo_filtros
from styles import (
    inject_css,
    encabezado_pagina,
    kpi_card,
    COLOR_PRINCIPAL,
    COLOR_ACENTO,
    COLOR_BORDE,
    COLOR_TEXTO_SECUNDARIO,
    COLOR_FONDO_VERDE,
    FUENTE_DATOS,
)
from modelo_utils import ETNIAS

CARPETA_SCRIPT = Path(__file__).resolve().parent
CARPETA_PROYECTO = CARPETA_SCRIPT.parent
RUTA_CSV = CARPETA_PROYECTO / "data" / "procesada" / "dataset_hipotiroidismo_final_clean.csv"

VARIABLES = {
    "edad": "Edad",
    "ratio_ingreso_pobreza": "Ingreso / pobreza",
    "imc": "IMC",
    "circunferencia_cintura": "Cintura (cm)",
    "glucosa": "Glucosa",
    "insulina": "Insulina",
    "hba1c": "HbA1c (%)",
    "colesterol_total": "Colesterol total",
    "hdl": "HDL",
    "ldl": "LDL",
    "trigliceridos": "Triglicéridos",
}

VARIABLES_RANGO = [
    "edad", "imc", "circunferencia_cintura", "glucosa",
    "insulina", "hba1c", "colesterol_total", "trigliceridos",
]

VARIABLES_GRUPO = [
    "edad", "colesterol_total", "trigliceridos", "hdl", "imc", "circunferencia_cintura",
]

TODOS_LOS_CICLOS = "Todos los ciclos"
GRUPOS = {
    "Todas las pacientes": None,
    "Solo positivas": 1,
    "Solo negativas": 0,
}

ALTO_FILA = "min-height:400px; box-sizing:border-box;"


def nombre_etnia(codigo):
    if pd.isna(codigo):
        return "Sin dato"
    if codigo in ETNIAS:
        return ETNIAS[codigo]
    try:
        clave = f"{float(codigo):.1f}"
    except (TypeError, ValueError):
        return str(codigo)
    return ETNIAS.get(clave, str(codigo))


@st.cache_data
def cargar_nhanes():
    df = pd.read_csv(RUTA_CSV, sep=None, engine="python")
    df["grupo"] = df["riesgo_hipotiroidismo"].map({1: "Positivas", 0: "Negativas"})
    if "etnia" in df.columns:
        df["etnia_nombre"] = df["etnia"].apply(nombre_etnia)
    return df


def _formato(valor):
    if pd.isna(valor):
        return "—"
    if abs(valor) >= 100:
        return f"{valor:,.0f}"
    if float(valor).is_integer():
        return f"{valor:.0f}"
    return f"{valor:.1f}"


def _html_rangos(df):
    filas = []
    for variable in VARIABLES_RANGO:
        serie = df[variable].dropna()
        minimo, maximo = serie.min(), serie.max()
        p25, mediana, p75 = serie.quantile([0.25, 0.5, 0.75])
        amplitud = (maximo - minimo) or 1
        izq = (p25 - minimo) / amplitud * 100
        ancho = max((p75 - p25) / amplitud * 100, 1)
        marca = (mediana - minimo) / amplitud * 100
        filas.append(f"""
            <div style="display:grid; grid-template-columns:140px minmax(0,1fr) 150px; gap:12px; align-items:center; font-size:14px;">
                <span>{VARIABLES[variable]}</span>
                <div style="position:relative; height:8px; border-radius:4px; background:#DCE3DF;">
                    <div style="position:absolute; left:{izq:.1f}%; width:{ancho:.1f}%; top:0; bottom:0; border-radius:4px; background:#9FC9C4;"></div>
                    <div style="position:absolute; left:calc({marca:.1f}% - 2px); top:-4px; width:4px; height:16px; border-radius:2px; background:{COLOR_PRINCIPAL};"></div>
                </div>
                <span style="font-family:{FUENTE_DATOS}; font-size:12px; color:{COLOR_TEXTO_SECUNDARIO};">{_formato(minimo)} · {_formato(mediana)} · {_formato(maximo)}</span>
            </div>
        """)
    return "".join(filas)


def _html_ciclos(df_total):
    resumen = (
        df_total.groupby("ciclo")
        .agg(registros=("riesgo_hipotiroidismo", "size"), positivas=("riesgo_hipotiroidismo", "sum"))
        .reset_index()
        .sort_values("ciclo")
    )
    filas = "".join(
        f'<tr><th scope="row" style="font-weight:500;">{fila.ciclo}</th>'
        f"<td>{fila.registros:,}</td><td>{fila.positivas}</td>"
        f"<td>{fila.positivas / fila.registros:.1%}</td></tr>"
        for fila in resumen.itertuples()
    )
    total = len(df_total)
    positivas = int(df_total["riesgo_hipotiroidismo"].sum())
    filas += (
        '<tr><th scope="row" style="font-weight:600;">Total</th>'
        f'<td style="font-weight:600;">{total:,}</td>'
        f'<td style="font-weight:600;">{positivas}</td>'
        f'<td style="font-weight:600;">{positivas / total:.1%}</td></tr>'
    )
    return (
        '<table class="hc-tabla"><thead><tr>'
        '<th scope="col" style="width:34%">Ciclo</th>'
        '<th scope="col" style="width:22%">Registros</th>'
        '<th scope="col" style="width:22%">Positivas</th>'
        '<th scope="col" style="width:22%">%</th>'
        f"</tr></thead><tbody>{filas}</tbody></table>"
    )


def _html_medianas(df):
    medianas = (
        df.groupby("grupo")[VARIABLES_GRUPO]
        .median()
        .reindex(["Positivas", "Negativas"])
    )
    filas = []
    for variable in VARIABLES_GRUPO:
        positivas = medianas.loc["Positivas", variable]
        negativas = medianas.loc["Negativas", variable]
        if pd.isna(positivas) or pd.isna(negativas) or negativas == 0:
            diferencia = "—"
            color = COLOR_TEXTO_SECUNDARIO
        else:
            cambio = (positivas - negativas) / negativas * 100
            diferencia = f"{cambio:+.1f}%"
            if round(cambio, 1) == 0:
                color = COLOR_TEXTO_SECUNDARIO
            else:
                color = COLOR_ACENTO if cambio > 0 else COLOR_PRINCIPAL
        filas.append(
            f'<tr><th scope="row" style="font-weight:500;">{VARIABLES[variable]}</th>'
            f"<td>{_formato(positivas)}</td><td>{_formato(negativas)}</td>"
            f'<td style="color:{color}; font-weight:600;">{diferencia}</td></tr>'
        )
    return (
        '<table class="hc-tabla"><thead><tr>'
        '<th scope="col" style="width:34%">Variable</th>'
        '<th scope="col" style="width:22%">Positivas</th>'
        '<th scope="col" style="width:22%">Negativas</th>'
        '<th scope="col" style="width:22%">Diferencia</th>'
        f'</tr></thead><tbody>{"".join(filas)}</tbody></table>'
    )


def _html_etnias(df):
    por_etnia = (
        df.groupby("etnia_nombre")
        .agg(n=("riesgo_hipotiroidismo", "size"), positivas=("riesgo_hipotiroidismo", "sum"))
        .reset_index()
    )
    por_etnia["prevalencia"] = por_etnia["positivas"] / por_etnia["n"] * 100
    por_etnia = por_etnia.sort_values("prevalencia", ascending=False)
    maximo = por_etnia["prevalencia"].max() or 1

    filas = []
    for fila in por_etnia.itertuples():
        ancho = fila.prevalencia / maximo * 100
        filas.append(f"""
            <div style="display:flex; flex-direction:column; gap:4px; font-size:14px;">
                <div style="display:flex; justify-content:space-between; gap:8px;">
                    <span>{fila.etnia_nombre}</span>
                    <span style="font-family:{FUENTE_DATOS}; font-size:12px; color:{COLOR_TEXTO_SECUNDARIO};">{fila.prevalencia:.1f}% · {fila.positivas}/{fila.n:,}</span>
                </div>
                <div style="height:8px; border-radius:4px; background:{COLOR_BORDE};">
                    <div style="width:{ancho:.1f}%; height:100%; border-radius:4px; background:{COLOR_PRINCIPAL};"></div>
                </div>
            </div>
        """)
    return "".join(filas)


def _limpio(contenido):
    return re.sub(r"\s*\n\s*", " ", contenido).strip()


def render():
    inject_css()

    st.markdown(
        encabezado_pagina(
            "Explorador NHANES",
            "La población con la que se entrenó el modelo: mujeres de 18 a 49 años, "
            "sin embarazo ni medicación tiroidea.",
        ),
        unsafe_allow_html=True,
    )
    st.markdown("<div style='height:18px'></div>", unsafe_allow_html=True)

    if not RUTA_CSV.exists():
        st.error(f"No se encontró el dataset limpio en {RUTA_CSV}. Ejecuta preparacion_datos_final.py.")
        return

    df_total = cargar_nhanes()

    faltantes = [col for col in list(VARIABLES) + ["riesgo_hipotiroidismo", "ciclo"] if col not in df_total.columns]
    if faltantes:
        st.error(f"Al dataset le faltan columnas: {', '.join(faltantes)}")
        return

    ciclos = sorted(df_total["ciclo"].dropna().unique())
    titulo_filtros()
    with st.sidebar:
        ciclo = st.selectbox("Ciclo", [TODOS_LOS_CICLOS] + ciclos)
        grupo = st.selectbox("Grupo", list(GRUPOS.keys()))

    df = df_total if ciclo == TODOS_LOS_CICLOS else df_total[df_total["ciclo"] == ciclo]
    df_grupo = df if GRUPOS[grupo] is None else df[df["riesgo_hipotiroidismo"] == GRUPOS[grupo]]

    total = len(df)
    n_positivas = int(df["riesgo_hipotiroidismo"].sum())

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        st.markdown(kpi_card("Registros", f"{total:,}", detalle="Tras limpieza e imputación"), unsafe_allow_html=True)
    with c2:
        st.markdown(
            kpi_card(
                "Casos positivos",
                f"{n_positivas} · {n_positivas / total:.1%}" if total else "0",
                color_valor=COLOR_ACENTO,
                detalle="Desde TSH y T4 libre",
            ),
            unsafe_allow_html=True,
        )
    with c3:
        st.markdown(kpi_card("Variables", "16", detalle="11 numéricas + 5 de etnia"), unsafe_allow_html=True)
    with c4:
        st.markdown(
            kpi_card("Edad mediana", f"{df['edad'].median():.0f}", detalle="Rango 18–49"),
            unsafe_allow_html=True,
        )

    st.markdown("<div style='height:16px'></div>", unsafe_allow_html=True)

    col_rangos, col_ciclos = st.columns([3, 2])

    with col_rangos:
        if df_grupo.empty:
            contenido_rangos = f'<p style="color:{COLOR_TEXTO_SECUNDARIO}; font-size:14px;">No hay registros para este filtro.</p>'
        else:
            contenido_rangos = _html_rangos(df_grupo)
        st.markdown(
            _limpio(f"""
            <div class="hc-card" style="{ALTO_FILA}">
                <div style="display:flex; justify-content:space-between; gap:8px; flex-wrap:wrap;">
                    <div class="hc-lbl">Distribución · mín · mediana · máx</div>
                    <span style="font-size:12px; color:{COLOR_TEXTO_SECUNDARIO};">Banda = 50% central · cola larga = valores extremos</span>
                </div>
                <div style="display:flex; flex-direction:column; gap:16px; margin-top:6px;">{contenido_rangos}</div>
            </div>
            """),
            unsafe_allow_html=True,
        )

    with col_ciclos:
        st.markdown(
            _limpio(f"""
            <div class="hc-card" style="{ALTO_FILA}">
                <div class="hc-lbl">Comparación entre ciclos</div>
                {_html_ciclos(df_total)}
            </div>
            """),
            unsafe_allow_html=True,
        )

    col_medianas, col_etnias = st.columns([3, 2])

    with col_medianas:
        if n_positivas == 0:
            contenido_medianas = f'<p style="color:{COLOR_TEXTO_SECUNDARIO}; font-size:14px;">Este ciclo no tiene casos positivos para comparar.</p>'
        else:
            contenido_medianas = _html_medianas(df)
        st.markdown(
            _limpio(f"""
            <div class="hc-card" style="{ALTO_FILA}">
                <div class="hc-lbl">Mediana por grupo · positivas vs. negativas</div>
                {contenido_medianas}
            </div>
            """),
            unsafe_allow_html=True,
        )

    with col_etnias:
        if "etnia_nombre" not in df.columns:
            contenido_etnias = f'<p style="color:{COLOR_TEXTO_SECUNDARIO}; font-size:14px;">El dataset no trae la columna de etnia.</p>'
        else:
            contenido_etnias = _html_etnias(df)
        st.markdown(
            _limpio(f"""
            <div class="hc-card" style="{ALTO_FILA}">
                <div class="hc-lbl">Prevalencia por etnia</div>
                <div style="display:flex; flex-direction:column; gap:12px;">{contenido_etnias}</div>
                <p style="margin:14px 0 0 0; font-size:12px; color:{COLOR_TEXTO_SECUNDARIO}; line-height:1.5;">
                    La etnia pesa 37% en el modelo (28% solo «Blanca no hispana»): conviene ver de dónde sale.
                </p>
            </div>
            """),
            unsafe_allow_html=True,
        )
