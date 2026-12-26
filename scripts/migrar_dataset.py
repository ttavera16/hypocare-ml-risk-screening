"""Migración del dataset limpio (NHANES 2007-2012) a SQLite"""

import sqlite3
from pathlib import Path

import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier
from imblearn.over_sampling import SMOTE

from crear_base_datos import crear_tablas

# Configuración de rutas
CARPETA_SCRIPT = Path(__file__).resolve().parent
CARPETA_PROYECTO = CARPETA_SCRIPT.parent
CARPETA_PROCESADA = CARPETA_PROYECTO / "data" / "procesada"
CARPETA_BASE_DATOS = CARPETA_PROYECTO / "data" / "base_datos"
CARPETA_BASE_DATOS.mkdir(parents=True, exist_ok=True)

RUTA_CSV = CARPETA_PROCESADA / "dataset_hipotiroidismo_final_clean.csv"
RUTA_DB = CARPETA_BASE_DATOS / "hipotiroidismo.db"

UMBRAL = 0.15
VERSION_MODELO = "v4_migracion"

# Crear BD y tablas
crear_tablas(RUTA_DB)

# Cargar datos y entrenar el modelo
df = pd.read_csv(RUTA_CSV)

df_crudo = df.copy()

df_encoded = pd.get_dummies(df, columns=['etnia'], prefix='etnia')

X = df_encoded.drop(columns=['riesgo_hipotiroidismo', 'SEQN', 'ciclo'])
y = df_encoded['riesgo_hipotiroidismo']

X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, random_state=42, stratify=y
)

smote = SMOTE(random_state=42)
X_train_smote, y_train_smote = smote.fit_resample(X_train, y_train)

modelo = RandomForestClassifier(random_state=42)
modelo.fit(X_train_smote, y_train_smote)

proba_todos = modelo.predict_proba(X)[:, 1]

# Insertar pacientes y predicciones
conexion = sqlite3.connect(RUTA_DB)
cursor = conexion.cursor()
cursor.execute("PRAGMA foreign_keys = ON;")

insertados = 0
omitidos = 0

for i, fila in df_crudo.iterrows():
    seqn = str(fila['SEQN'])

    cursor.execute("SELECT id_paciente FROM pacientes WHERE seqn = ?", (seqn,))
    if cursor.fetchone() is not None:
        omitidos += 1
        continue

    cursor.execute("""
        INSERT INTO pacientes (
            seqn, ciclo, nombre, edad, etnia, ratio_ingreso_pobreza,
            glucosa, insulina, hba1c, colesterol_total, hdl, ldl,
            trigliceridos, imc, circunferencia_cintura
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        seqn,
        fila['ciclo'],
        None,
        int(fila['edad']),
        str(fila['etnia']),
        float(fila['ratio_ingreso_pobreza']),
        float(fila['glucosa']),
        float(fila['insulina']),
        float(fila['hba1c']),
        float(fila['colesterol_total']),
        float(fila['hdl']),
        float(fila['ldl']),
        float(fila['trigliceridos']),
        float(fila['imc']),
        float(fila['circunferencia_cintura']),
    ))

    id_paciente = cursor.lastrowid

    probabilidad = float(proba_todos[i])
    clasificacion = "riesgo" if probabilidad >= UMBRAL else "no_riesgo"

    cursor.execute("""
        INSERT INTO predicciones (
            id_paciente, probabilidad_riesgo, clasificacion, version_modelo
        ) VALUES (?, ?, ?, ?)
    """, (id_paciente, probabilidad, clasificacion, VERSION_MODELO))

    insertados += 1

conexion.commit()
conexion.close()

print(f"Migración completa: {insertados} pacientes insertados, {omitidos} omitidos (ya existían).")
print(f"Base de datos: {RUTA_DB}")
