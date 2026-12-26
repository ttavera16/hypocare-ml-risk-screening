from pathlib import Path

import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier
from imblearn.over_sampling import SMOTE

# Configuración de rutas
CARPETA_SCRIPT = Path(__file__).resolve().parent
CARPETA_PROYECTO = CARPETA_SCRIPT.parent
CARPETA_PROCESADA = CARPETA_PROYECTO / "data" / "procesada"
RUTA_CSV = CARPETA_PROCESADA / "dataset_hipotiroidismo_final_clean.csv"

UMBRAL = 0.15

ETNIAS = {
    "1.0": "Mexicano-americana",
    "2.0": "Otra hispana",
    "3.0": "Blanca no hispana",
    "4.0": "Negra no hispana",
    "5.0": "Otra raza / multirracial",
}

RATIO_INGRESO_POBREZA = {
    "Muy bajo": 0.5,
    "Bajo": 1.2,
    "Medio": 2.5,
    "Alto": 4.0,
    "Muy alto": 5.0,
}


def entrenar_modelo():
    df = pd.read_csv(RUTA_CSV)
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

    return modelo, list(X.columns)


def predecir_paciente(datos: dict, modelo, columnas_modelo):
    fila = pd.DataFrame([datos])
    fila_encoded = pd.get_dummies(fila, columns=['etnia'], prefix='etnia')

    fila_encoded = fila_encoded.reindex(columns=columnas_modelo, fill_value=0)

    probabilidad = float(modelo.predict_proba(fila_encoded)[:, 1][0])
    clasificacion = "riesgo" if probabilidad >= UMBRAL else "no_riesgo"

    return probabilidad, clasificacion
