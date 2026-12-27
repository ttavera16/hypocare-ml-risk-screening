"""Panel de tamizaje — HypoCare"""

from html import escape
from pathlib import Path
import re
import sqlite3

import pandas as pd
import streamlit as st

from sidebar import titulo_filtros
from styles import (
    inject_css,
    encabezado_pagina,
    kpi_card,
    COLOR_PRINCIPAL,
    COLOR_PRINCIPAL_OSCURO,
    COLOR_ACENTO,
    COLOR_BORDE,
    COLOR_TEXTO_PRINCIPAL,
    COLOR_TEXTO_SECUNDARIO,
    COLOR_TEXTO_SUAVE,
    COLOR_FONDO_VERDE,
    COLOR_FONDO_SUAVE,
    COLOR_FONDO_NARANJA,
    COLOR_TEXTO_NARANJA,
    COLOR_FONDO_AMARILLO,
    COLOR_RIESGO_BAJO,
    COLOR_RIESGO_INTERMEDIO,
    COLOR_RIESGO_ALTO,
    COLOR_TEXTO_AMARILLO,
    FUENTE_DATOS,
)

CARPETA_SCRIPT = Path(__file__).resolve().parent
CARPETA_PROYECTO = CARPETA_SCRIPT.parent
RUTA_DB = CARPETA_PROYECTO / "data" / "base_datos" / "hipotiroidismo.db"
RUTA_CSV = CARPETA_PROYECTO / "data" / "procesada" / "dataset_hipotiroidismo_final_clean.csv"

UMBRAL_DECISION = 0.15
BANDA_INTERMEDIO = 0.40
FILAS_COLA = 10
DIAS_ALERTA_PENDIENTE = 14

ESTADO_SIN_REFERIR = "Sin referir"
ESTADO_PENDIENTE = "Pendiente de resultado"
ESTADO_CONFIRMADA = "Confirmada"
ESTADO_DESCARTADA = "Descartada"
ESTADO_NO_REQUIERE = "No requiere"

ESTILO_ESTADO = {
    ESTADO_SIN_REFERIR: (COLOR_FONDO_NARANJA, COLOR_TEXTO_NARANJA, "Sin referir"),
    ESTADO_PENDIENTE: (COLOR_FONDO_AMARILLO, COLOR_TEXTO_AMARILLO, "Pendiente lab"),
    ESTADO_CONFIRMADA: (COLOR_FONDO_VERDE, COLOR_PRINCIPAL_OSCURO, "Confirmada"),
    ESTADO_DESCARTADA: (COLOR_FONDO_SUAVE, COLOR_TEXTO_SUAVE, "Descartada"),
}

PERIODOS = {
    "Últimos 7 días": 7,
    "Últimos 30 días": 30,
    "Últimos 90 días": 90,
    "Todo el historial": None,
}

FILTRO_ESTADO = {
    "Todos": [ESTADO_SIN_REFERIR, ESTADO_PENDIENTE],
    "Sin referir": [ESTADO_SIN_REFERIR],
    "Pendiente de resultado": [ESTADO_PENDIENTE],
}

ORIGENES = {
    "Todos los registros": True,
    "Solo registros clínicos": False,
}

INDICADORES_DESTACADOS = [
    ("edad", "Edad", "alto"),
    ("colesterol_total", "Colesterol total", "alto"),
    ("trigliceridos", "Triglicéridos", "alto"),
    ("hdl", "HDL bajo", "bajo"),
    ("circunferencia_cintura", "Cintura", "alto"),
    ("ldl", "LDL", "alto"),
    ("imc", "IMC", "alto"),
    ("insulina", "Insulina", "alto"),
    ("glucosa", "Glucosa", "alto"),
    ("hba1c", "HbA1c", "alto"),
]


def crear_tabla_seguimiento():
    conexion = sqlite3.connect(RUTA_DB)
    try:
        conexion.execute("""
            CREATE TABLE IF NOT EXISTS seguimiento_laboratorio (
                id_paciente INTEGER PRIMARY KEY,
                estado TEXT NOT NULL,
                fecha_actualizacion TEXT DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (id_paciente) REFERENCES pacientes (id_paciente)
            )
        """)
        conexion.commit()
    finally:
        conexion.close()


def guardar_estado(id_paciente, estado):
    conexion = sqlite3.connect(RUTA_DB)
    try:
        conexion.execute("PRAGMA foreign_keys = ON;")
        conexion.execute(
            """
            INSERT INTO seguimiento_laboratorio (id_paciente, estado)
            VALUES (?, ?)
            ON CONFLICT (id_paciente) DO UPDATE SET
                estado = excluded.estado,
                fecha_actualizacion = CURRENT_TIMESTAMP
            """,
            (id_paciente, estado),
        )
        conexion.commit()
    finally:
        conexion.close()


@st.cache_data
def cargar_percentiles_cohorte():
    columnas = [col for col, _, _ in INDICADORES_DESTACADOS]
    df = pd.read_csv(RUTA_CSV, sep=None, engine="python", usecols=columnas)
    return df.quantile(0.75).to_dict(), df.quantile(0.25).to_dict()


def etiqueta_nivel(probabilidad):
    if probabilidad < UMBRAL_DECISION:
        return "Riesgo bajo"
    if probabilidad < BANDA_INTERMEDIO:
        return "Riesgo intermedio"
    return "Riesgo elevado"


def indicadores_destacados(fila, p75, p25):
    destacados = []
    for columna, nombre, direccion in INDICADORES_DESTACADOS:
        valor = fila[columna]
        if pd.isna(valor):
            continue
        if direccion == "alto" and valor > p75[columna]:
            destacados.append(nombre)
        elif direccion == "bajo" and valor < p25[columna]:
            destacados.append(nombre)
        if len(destacados) == 3:
            break
    return ", ".join(destacados) if destacados else "—"


def cargar_evaluaciones(incluir_nhanes):
    consulta = """
        SELECT
            p.id_paciente, p.nombre, p.edad, p.ciclo,
            p.colesterol_total, p.trigliceridos, p.hdl, p.ldl,
            p.circunferencia_cintura, p.imc, p.insulina, p.glucosa, p.hba1c,
            pr.probabilidad_riesgo, pr.fecha_evaluacion,
            s.estado, s.fecha_actualizacion
        FROM pacientes p
        JOIN predicciones pr ON pr.id_prediccion = (
            SELECT MAX(id_prediccion) FROM predicciones
            WHERE id_paciente = p.id_paciente
        )
        LEFT JOIN seguimiento_laboratorio s ON s.id_paciente = p.id_paciente
    """
    if not incluir_nhanes:
        consulta += " WHERE p.ciclo IS NULL"

    conexion = sqlite3.connect(RUTA_DB)
    try:
        df = pd.read_sql_query(consulta, conexion)
    finally:
        conexion.close()

    df["fecha_evaluacion"] = pd.to_datetime(df["fecha_evaluacion"], errors="coerce")
    df["fecha_actualizacion"] = pd.to_datetime(df["fecha_actualizacion"], errors="coerce")
    df["requiere_prueba"] = df["probabilidad_riesgo"] >= UMBRAL_DECISION
    df["estado"] = df["estado"].fillna(
        df["requiere_prueba"].map({True: ESTADO_SIN_REFERIR, False: ESTADO_NO_REQUIERE})
    )
    df["nivel"] = df["probabilidad_riesgo"].apply(etiqueta_nivel)
    df["nombre"] = df["nombre"].fillna("Sin nombre")
    return df


def filtrar_periodo(df, dias, desplazamiento=0):
    if dias is None:
        return df
    ahora = pd.Timestamp.now()
    fin = ahora - pd.Timedelta(days=dias * desplazamiento)
    inicio = fin - pd.Timedelta(days=dias)
    return df[(df["fecha_evaluacion"] >= inicio) & (df["fecha_evaluacion"] < fin)]


def _pill_estado(estado):
    fondo, color, texto = ESTILO_ESTADO.get(estado, (COLOR_FONDO_SUAVE, COLOR_TEXTO_SUAVE, estado))
    return f'<span class="hc-pill" style="background:{fondo}; color:{color};">{texto}</span>'


def _barra_riesgo(probabilidad):
    ancho = min(max(probabilidad, 0), 1) * 100
    return (
        '<div style="display:flex; align-items:center; gap:8px;">'
        f'<div style="flex:1; height:8px; border-radius:4px; background:{COLOR_BORDE};">'
        f'<div style="width:{ancho:.0f}%; height:100%; border-radius:4px; background:{COLOR_ACENTO};"></div></div>'
        f'<span class="hc-mono">{probabilidad:.2f}</span></div>'
    )


def _html_cola(cola, p75, p25):
    filas = []
    for fila in cola.itertuples():
        fecha = fila.fecha_evaluacion.strftime("%d/%m/%Y") if pd.notna(fila.fecha_evaluacion) else "—"
        nombre = escape(str(fila.nombre))
        filas.append(
            "<tr>"
            f'<th scope="row" class="hc-mono" style="font-weight:500;">PAC-{fila.id_paciente:04d}'
            f'<div style="font-family:IBM Plex Sans, sans-serif; font-size:12px; color:{COLOR_TEXTO_SECUNDARIO}; font-weight:400;">{nombre}</div></th>'
            f"<td>{fila.edad}</td>"
            f"<td>{_barra_riesgo(fila.probabilidad_riesgo)}</td>"
            f"<td>{indicadores_destacados(fila._asdict(), p75, p25)}</td>"
            f"<td>{_pill_estado(fila.estado)}</td>"
            f"<td>{fecha}</td>"
            "</tr>"
        )
    return (
        '<div style="overflow-x:auto;"><table class="hc-tabla" style="min-width:720px;">'
        "<thead><tr>"
        '<th scope="col" style="width:16%">Paciente</th>'
        '<th scope="col" style="width:7%">Edad</th>'
        '<th scope="col" style="width:22%">Riesgo</th>'
        '<th scope="col" style="width:28%">Indicadores destacados</th>'
        '<th scope="col" style="width:15%">Estado</th>'
        '<th scope="col" style="width:12%">Evaluada</th>'
        "</tr></thead><tbody>"
        + "".join(filas)
        + "</tbody></table></div>"
    )


def _html_distribucion(df):
    total = len(df)
    bandas = [
        ("Riesgo bajo", f"< {UMBRAL_DECISION:.2f}", df["probabilidad_riesgo"] < UMBRAL_DECISION, COLOR_RIESGO_BAJO),
        (
            "Riesgo intermedio",
            f"{UMBRAL_DECISION:.2f} – {BANDA_INTERMEDIO:.2f}",
            (df["probabilidad_riesgo"] >= UMBRAL_DECISION) & (df["probabilidad_riesgo"] < BANDA_INTERMEDIO),
            COLOR_RIESGO_INTERMEDIO,
        ),
        ("Riesgo elevado", f"≥ {BANDA_INTERMEDIO:.2f}", df["probabilidad_riesgo"] >= BANDA_INTERMEDIO, COLOR_RIESGO_ALTO),
    ]
    segmentos = []
    filas = []
    for nombre, rango, mascara, color in bandas:
        cantidad = int(mascara.sum())
        porcentaje = cantidad / total * 100 if total else 0
        if cantidad:
            segmentos.append(f'<div style="width:{porcentaje:.2f}%; background:{color};" title="{nombre}: {cantidad}"></div>')
        filas.append(
            '<div style="display:flex; align-items:center; gap:10px; font-size:14px;">'
            f'<span style="flex:none; width:10px; height:10px; border-radius:3px; background:{color};"></span>'
            f'<span style="flex:1;">{nombre} <span style="font-family:{FUENTE_DATOS}; font-size:12px; color:{COLOR_TEXTO_SECUNDARIO};">{rango}</span></span>'
            f'<b>{cantidad:,}</b>'
            f'<span style="font-family:{FUENTE_DATOS}; font-size:12px; color:{COLOR_TEXTO_SECUNDARIO}; width:44px; text-align:right;">{porcentaje:.0f}%</span>'
            "</div>"
        )
    return (
        f'<div style="display:flex; gap:2px; height:14px; border-radius:7px; overflow:hidden; background:{COLOR_BORDE};">'
        + "".join(segmentos)
        + '</div><div style="display:flex; flex-direction:column; gap:10px;">'
        + "".join(filas)
        + "</div>"
    )


def _limpio(contenido):
    return re.sub(r"\s*\n\s*", " ", contenido).strip()


def render():
    inject_css()
    crear_tabla_seguimiento()

    titulo_filtros()
    with st.sidebar:
        periodo = st.selectbox("Periodo", list(PERIODOS.keys()), index=3)
        filtro_estado = st.selectbox("Estado", list(FILTRO_ESTADO.keys()))
        origen = st.selectbox("Origen", list(ORIGENES.keys()))

    st.markdown(
        encabezado_pagina(
            "Panel de tamizaje",
            "Quién debe hacerse TSH + T4 libre primero, y qué pasó con las referidas.",
        )
        + f'<div style="font-family:{FUENTE_DATOS}; font-size:12px; color:{COLOR_TEXTO_SECUNDARIO}; margin-top:8px;">'
        "Modelo: Random Forest + SMOTE · entrenado con NHANES 2007–2012 (2,261 registros)</div>",
        unsafe_allow_html=True,
    )
    st.markdown("<div style='height:18px'></div>", unsafe_allow_html=True)

    dias = PERIODOS[periodo]
    df_todo = cargar_evaluaciones(ORIGENES[origen])
    df = filtrar_periodo(df_todo, dias)

    if df.empty:
        st.info(
            "No hay evaluaciones en este periodo. Registra una paciente en «Nuevo análisis» "
            "o elige «Todos los registros» en Origen."
        )
        return

    total = len(df)
    n_requieren = int(df["requiere_prueba"].sum())
    n_intermedio = int(((df["probabilidad_riesgo"] >= UMBRAL_DECISION) & (df["probabilidad_riesgo"] < BANDA_INTERMEDIO)).sum())
    n_elevado = int((df["probabilidad_riesgo"] >= BANDA_INTERMEDIO).sum())
    pendientes = df[df["estado"] == ESTADO_PENDIENTE]
    n_pendientes = len(pendientes)
    limite_alerta = pd.Timestamp.now() - pd.Timedelta(days=DIAS_ALERTA_PENDIENTE)
    n_pendientes_viejos = int((pendientes["fecha_actualizacion"] < limite_alerta).sum())
    n_confirmadas = int((df["estado"] == ESTADO_CONFIRMADA).sum())
    n_descartadas = int((df["estado"] == ESTADO_DESCARTADA).sum())
    n_con_resultado = n_confirmadas + n_descartadas

    if dias is None:
        detalle_total = "Todo el historial"
    else:
        diferencia = total - len(filtrar_periodo(df_todo, dias, desplazamiento=1))
        detalle_total = f"{diferencia:+d} vs. periodo anterior"

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        st.markdown(kpi_card("Evaluadas", f"{total:,}", detalle=detalle_total), unsafe_allow_html=True)
    with c2:
        st.markdown(
            kpi_card(
                "Requieren TSH + T4 libre",
                f"{n_requieren:,} · {n_requieren / total:.0%}",
                color_valor=COLOR_ACENTO,
                detalle=f"Intermedio {n_intermedio:,} · Elevado {n_elevado:,}",
            ),
            unsafe_allow_html=True,
        )
    with c3:
        st.markdown(
            kpi_card(
                "Pendientes de resultado",
                f"{n_pendientes:,}",
                detalle=f"Más de {DIAS_ALERTA_PENDIENTE} días: {n_pendientes_viejos}",
            ),
            unsafe_allow_html=True,
        )
    with c4:
        st.markdown(
            kpi_card(
                "Casos confirmados",
                f"{n_confirmadas:,}",
                color_valor=COLOR_PRINCIPAL,
                detalle=f"De {n_con_resultado} con resultado",
            ),
            unsafe_allow_html=True,
        )

    st.markdown("<div style='height:16px'></div>", unsafe_allow_html=True)

    cola = df[df["requiere_prueba"] & df["estado"].isin(FILTRO_ESTADO[filtro_estado])]
    cola = cola.sort_values("probabilidad_riesgo", ascending=False)
    p75, p25 = cargar_percentiles_cohorte()

    with st.container(border=True, key="tarjeta_cola"):
        col_lbl, col_exportar = st.columns([5, 1])
        with col_lbl:
            st.markdown(
                f'<div class="hc-lbl" style="margin:4px 0 0 0;">Cola de prioridad · riesgo ≥ {UMBRAL_DECISION:.2f}</div>',
                unsafe_allow_html=True,
            )
        with col_exportar:
            exportar = cola[["id_paciente", "nombre", "edad", "probabilidad_riesgo", "estado", "fecha_evaluacion"]]
            st.download_button(
                "Exportar CSV",
                exportar.to_csv(index=False).encode("utf-8"),
                file_name="cola_prioridad.csv",
                mime="text/csv",
            )

        if cola.empty:
            st.markdown(
                f'<p style="color:{COLOR_TEXTO_SECUNDARIO}; font-size:14px; margin:8px 0;">'
                "No hay pacientes pendientes de prueba confirmatoria.</p>",
                unsafe_allow_html=True,
            )
        else:
            st.markdown(_html_cola(cola.head(FILAS_COLA), p75, p25), unsafe_allow_html=True)
            st.markdown(
                f'<p style="color:{COLOR_TEXTO_SECUNDARIO}; font-size:12px; margin:10px 0 4px 0;">'
                f"Mostrando {min(FILAS_COLA, len(cola))} de {len(cola)}. Indicadores destacados: por encima del "
                "percentil 75 de la cohorte NHANES (HDL: por debajo del 25), en orden de importancia para el modelo.</p>",
                unsafe_allow_html=True,
            )
            if len(cola) > FILAS_COLA:
                with st.expander(f"Ver las {len(cola)} pacientes"):
                    st.dataframe(
                        pd.DataFrame({
                            "Paciente": cola["id_paciente"].map(lambda i: f"PAC-{i:04d}"),
                            "Nombre": cola["nombre"],
                            "Edad": cola["edad"],
                            "Riesgo": cola["probabilidad_riesgo"],
                            "Estado": cola["estado"],
                            "Evaluada": cola["fecha_evaluacion"].dt.strftime("%d/%m/%Y"),
                        }),
                        hide_index=True,
                        width="stretch",
                        column_config={
                            "Riesgo": st.column_config.ProgressColumn("Riesgo", min_value=0, max_value=1, format="%.2f"),
                        },
                    )

    st.markdown("<div style='height:4px'></div>", unsafe_allow_html=True)

    col_dist, col_seg = st.columns(2)

    with col_dist:
        st.markdown(
            _limpio(f"""
            <div class="hc-card" style="height:330px; box-sizing:border-box; display:flex; flex-direction:column; gap:14px;">
                <div class="hc-lbl" style="margin:0;">Distribución de riesgo</div>
                {_html_distribucion(df)}
                <div style="padding:12px; border-radius:8px; background:{COLOR_FONDO_SUAVE}; font-size:13px; line-height:1.5; margin-top:auto;">
                    Se refieren a TSH + T4 libre las pacientes con riesgo intermedio o elevado
                    (probabilidad ≥ {UMBRAL_DECISION:.2f}).
                </div>
            </div>
            """),
            unsafe_allow_html=True,
        )

    with col_seg:
        n_pend_ref = n_pendientes
        n_referidas = n_pend_ref + n_con_resultado
        if n_referidas:
            ancho_conf = n_confirmadas / n_referidas * 100
            ancho_desc = n_descartadas / n_referidas * 100
            ancho_pend = n_pend_ref / n_referidas * 100
        else:
            ancho_conf = ancho_desc = ancho_pend = 0

        st.markdown(
            _limpio(f"""
            <div class="hc-card" style="height:330px; box-sizing:border-box; display:flex; flex-direction:column; gap:14px;">
                <div class="hc-lbl" style="margin:0;">Seguimiento de referidas</div>
                <div style="display:flex; height:14px; border-radius:7px; overflow:hidden; background:{COLOR_BORDE};">
                    <div style="width:{ancho_conf:.1f}%; background:{COLOR_PRINCIPAL};"></div>
                    <div style="width:{ancho_desc:.1f}%; background:#B9C4BF;"></div>
                    <div style="width:{ancho_pend:.1f}%; background:#F2C94C;"></div>
                </div>
                <div style="display:flex; flex-direction:column; gap:8px; font-size:14px;">
                    <div style="display:flex; justify-content:space-between;"><span>Confirmadas</span><b>{n_confirmadas}</b></div>
                    <div style="display:flex; justify-content:space-between;"><span>Descartadas</span><b>{n_descartadas}</b></div>
                    <div style="display:flex; justify-content:space-between;"><span>Pendientes</span><b>{n_pend_ref}</b></div>
                </div>
            </div>
            """),
            unsafe_allow_html=True,
        )

    candidatas = df[df["requiere_prueba"]].sort_values("probabilidad_riesgo", ascending=False)

    with st.container(border=True, key="tarjeta_registro_lab"):
        st.markdown('<div class="hc-lbl">Registrar resultado de laboratorio</div>', unsafe_allow_html=True)

        if candidatas.empty:
            st.markdown(
                f'<p style="color:{COLOR_TEXTO_SECUNDARIO}; font-size:14px; margin:0;">'
                "Ninguna paciente supera el umbral en este periodo.</p>",
                unsafe_allow_html=True,
            )
        else:
            opciones = {
                f"PAC-{fila.id_paciente:04d} · {fila.nombre} · riesgo {fila.probabilidad_riesgo:.2f} · {fila.estado}": int(fila.id_paciente)
                for fila in candidatas.itertuples()
            }
            with st.form("form_seguimiento", border=False):
                col_paciente, col_estado, col_boton = st.columns([3, 2, 1], vertical_alignment="bottom")
                with col_paciente:
                    seleccion = st.selectbox("Paciente", list(opciones.keys()))
                with col_estado:
                    nuevo_estado = st.selectbox(
                        "Estado", [ESTADO_PENDIENTE, ESTADO_CONFIRMADA, ESTADO_DESCARTADA],
                    )
                with col_boton:
                    guardar = st.form_submit_button("Guardar", type="primary", width="stretch")
                if guardar:
                    guardar_estado(opciones[seleccion], nuevo_estado)
                    st.rerun()
