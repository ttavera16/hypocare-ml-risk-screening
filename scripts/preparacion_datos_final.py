"""Preparación de datos — Proyecto de Grado ITLA"""

import pandas as pd
import numpy as np
import os

pd.set_option('display.max_columns', None)
pd.set_option('display.width', 200)

# Rutas automáticas
from pathlib import Path

CARPETA_SCRIPT = Path(__file__).resolve().parent
CARPETA_PROYECTO = CARPETA_SCRIPT.parent

RUTAS_CICLOS = {
    'G': {'path': CARPETA_PROYECTO / 'data' / 'raw' / '2011-2012', 'label': '2011-2012'},
    'F': {'path': CARPETA_PROYECTO / 'data' / 'raw' / '2009-2010', 'label': '2009-2010'},
    'E': {'path': CARPETA_PROYECTO / 'data' / 'raw' / '2007-2008', 'label': '2007-2008'},
}

CARPETA_SALIDA = CARPETA_PROYECTO / 'data' / 'procesada'
CARPETA_LOGS = CARPETA_PROYECTO / 'logs'
os.makedirs(CARPETA_SALIDA, exist_ok=True)
os.makedirs(CARPETA_LOGS, exist_ok=True)

log = []
def report(msg=""):
    print(msg)
    log.append(str(msg))


# Procesar un ciclo completo
def process_cycle(path, suffix, cycle_label):
    report("\n" + "#" * 70)
    report(f"# PROCESANDO CICLO: {cycle_label} (sufijo _{suffix})")
    report("#" * 70)

    # Carga de archivos .xpt
    demo = pd.read_sas(path / f'DEMO_{suffix}.xpt', format='xport')
    thyrod = pd.read_sas(path / f'THYROD_{suffix}.xpt', format='xport')
    glu = pd.read_sas(path / f'GLU_{suffix}.xpt', format='xport')
    ghb = pd.read_sas(path / f'GHB_{suffix}.xpt', format='xport')
    tchol = pd.read_sas(path / f'TCHOL_{suffix}.xpt', format='xport')
    hdl = pd.read_sas(path / f'HDL_{suffix}.xpt', format='xport')
    trigly = pd.read_sas(path / f'TRIGLY_{suffix}.xpt', format='xport')
    bmx = pd.read_sas(path / f'BMX_{suffix}.xpt', format='xport')
    rxq = pd.read_sas(path / f'RXQ_RX_{suffix}.xpt', format='xport')

    report(f"DEMO_{suffix}:   {demo.shape[0]} registros")
    report(f"THYROD_{suffix}: {thyrod.shape[0]} registros")

    # Identificar uso de medicación tiroidea
    rxq['RXDDRUG_str'] = rxq['RXDDRUG'].apply(
        lambda x: x.decode('utf-8').strip() if isinstance(x, bytes) else x
    )
    seqn_thyroid_med = rxq[
        rxq['RXDDRUG_str'].str.contains(
            'THYROID|THYROXINE|LIOTHYRONINE', case=False, na=False
        )
    ]['SEQN'].unique()
    report(f"Personas con medicación tiroidea identificadas: {len(seqn_thyroid_med)}")

    # Filtrar población
    pop = demo[demo['RIAGENDR'] == 2].copy()
    report(f"Mujeres: {len(pop)}")

    pop = pop[(pop['RIDAGEYR'] >= 18) & (pop['RIDAGEYR'] <= 49)].copy()
    report(f"Mujeres 18-49 años: {len(pop)}")

    n_before = len(pop)
    pop = pop[pop['RIDEXPRG'] != 1].copy()
    report(f"Excluidas por embarazo: {n_before - len(pop)} -> quedan {len(pop)}")

    n_before = len(pop)
    pop = pop[~pop['SEQN'].isin(seqn_thyroid_med)].copy()
    report(f"Excluidas por medicación tiroidea: {n_before - len(pop)} -> quedan {len(pop)}")

    # Unir todos los archivos por SEQN
    df = pop[['SEQN', 'RIDAGEYR', 'RIDRETH1', 'INDFMPIR']].copy()
    df.columns = ['SEQN', 'edad', 'etnia', 'ratio_ingreso_pobreza']

    df = df.merge(thyrod[['SEQN', 'LBXTSH1', 'LBXT4F']], on='SEQN', how='left')
    df = df.merge(glu[['SEQN', 'LBXGLU', 'LBXIN']], on='SEQN', how='left')
    df = df.merge(ghb[['SEQN', 'LBXGH']], on='SEQN', how='left')
    df = df.merge(tchol[['SEQN', 'LBXTC']], on='SEQN', how='left')
    df = df.merge(hdl[['SEQN', 'LBDHDD']], on='SEQN', how='left')
    df = df.merge(trigly[['SEQN', 'LBXTR', 'LBDLDL']], on='SEQN', how='left')
    df = df.merge(bmx[['SEQN', 'BMXBMI', 'BMXWAIST']], on='SEQN', how='left')

    df.columns = [
        'SEQN', 'edad', 'etnia', 'ratio_ingreso_pobreza',
        'TSH', 'T4_libre', 'glucosa', 'insulina', 'hba1c',
        'colesterol_total', 'hdl', 'trigliceridos', 'ldl',
        'imc', 'circunferencia_cintura'
    ]

    # Construir variable dependiente
    n_before = len(df)
    df = df.dropna(subset=['TSH', 'T4_libre']).copy()
    report(f"Sin TSH/T4 disponible (excluidos): {n_before - len(df)} -> quedan {len(df)}")

    df['riesgo_hipotiroidismo'] = (
        (df['TSH'] > 4.5) & (df['T4_libre'] >= 0.6) & (df['T4_libre'] <= 1.6)
    ).astype(int)

    report(f"Casos positivos en {cycle_label}: {df['riesgo_hipotiroidismo'].sum()} "
           f"de {len(df)} ({df['riesgo_hipotiroidismo'].mean()*100:.2f}%)")

    # Evitar colisión de SEQN entre ciclos + eliminar TSH/T4
    df['SEQN'] = df['SEQN'].astype(str) + f'_{suffix}'
    df['ciclo'] = cycle_label
    df = df.drop(columns=['TSH', 'T4_libre'])

    return df


# Imputar valores faltantes
def imputar_faltantes(df):
    df_clean = df.copy()
    continuas = ['edad', 'ratio_ingreso_pobreza', 'glucosa', 'insulina', 'hba1c',
                 'colesterol_total', 'hdl', 'trigliceridos', 'ldl',
                 'imc', 'circunferencia_cintura']

    for col in continuas:
        if df_clean[col].isnull().sum() > 0:
            df_clean[col] = df_clean[col].fillna(df_clean[col].median())

    if df_clean['etnia'].isnull().sum() > 0:
        df_clean['etnia'] = df_clean['etnia'].fillna(df_clean['etnia'].mode()[0])

    return df_clean


# Ejecución principal
if __name__ == '__main__':

    # Procesar los 3 ciclos
    dataframes = []
    for suffix, info in RUTAS_CICLOS.items():
        df_ciclo = process_cycle(info['path'], suffix, info['label'])
        dataframes.append(df_ciclo)

    # Combinar en un solo dataset
    report("\n" + "=" * 70)
    report("COMBINANDO LOS 3 CICLOS")
    report("=" * 70)

    df_combined = pd.concat(dataframes, ignore_index=True)
    report(f"Total combinado: {len(df_combined)} registros")
    report(f"Distribución de la variable dependiente:")
    report(str(df_combined['riesgo_hipotiroidismo'].value_counts()))
    report(f"Prevalencia combinada: {df_combined['riesgo_hipotiroidismo'].mean()*100:.2f}%")
    report(f"\nDistribución por ciclo:")
    report(str(df_combined.groupby('ciclo')['riesgo_hipotiroidismo'].agg(['sum', 'count', 'mean'])))

    # Reporte de valores faltantes
    report("\n" + "=" * 70)
    report("VALORES FALTANTES (antes de imputar)")
    report("=" * 70)
    missing = df_combined.isnull().sum()
    missing_pct = (missing / len(df_combined) * 100).round(2)
    missing_report = pd.DataFrame({'faltantes': missing, 'porcentaje': missing_pct})
    missing_report = missing_report[missing_report['faltantes'] > 0].sort_values(
        'porcentaje', ascending=False
    )
    report(str(missing_report))

    # Guardar versión sin imputar
    ruta_raw = CARPETA_SALIDA / 'dataset_hipotiroidismo_final_raw.csv'
    df_combined.to_csv(ruta_raw, index=False)
    report(f"\nGuardado: {ruta_raw} ({len(df_combined)} registros, sin imputar)")

    # Imputar y guardar versión limpia
    df_clean = imputar_faltantes(df_combined)
    ruta_clean = CARPETA_SALIDA / 'dataset_hipotiroidismo_final_clean.csv'
    df_clean.to_csv(ruta_clean, index=False)
    report(f"Guardado: {ruta_clean} ({len(df_clean)} registros, imputado con mediana/moda)")

    # Guardar log completo del proceso
    ruta_log = CARPETA_LOGS / 'log_preparacion_final.txt'
    with open(ruta_log, 'w') as f:
        f.write('\n'.join(log))
    report(f"Guardado: {ruta_log}")
