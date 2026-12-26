
import pandas as pd
import matplotlib.pyplot as plt
from pathlib import Path
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import (
    accuracy_score, precision_score, recall_score, f1_score, roc_auc_score
)
from imblearn.over_sampling import SMOTE

# Rutas automáticas
CARPETA_SCRIPT = Path(__file__).resolve().parent
CARPETA_PROYECTO = CARPETA_SCRIPT.parent
CARPETA_PROCESADA = CARPETA_PROYECTO / 'data' / 'procesada'
CARPETA_RESULTADOS = CARPETA_PROYECTO / 'data' / 'modelado_final'
CARPETA_RESULTADOS.mkdir(parents=True, exist_ok=True)

UMBRAL_AJUSTADO = 0.15

# Carga de datos
df = pd.read_csv(CARPETA_PROCESADA / 'dataset_hipotiroidismo_final_clean.csv')

df = pd.get_dummies(df, columns=['etnia'], prefix='etnia')

X = df.drop(columns=['riesgo_hipotiroidismo', 'SEQN', 'ciclo'])
y = df['riesgo_hipotiroidismo']

# Split
X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, random_state=42, stratify=y
)

# Versión escalada
escalador = StandardScaler()
X_train_scaled = pd.DataFrame(
    escalador.fit_transform(X_train), columns=X_train.columns, index=X_train.index
)
X_test_scaled = pd.DataFrame(
    escalador.transform(X_test), columns=X_test.columns, index=X_test.index
)

# SMOTE
smote = SMOTE(random_state=42)
X_train_smote, y_train_smote = smote.fit_resample(X_train, y_train)

smote_scaled = SMOTE(random_state=42)
X_train_smote_scaled, y_train_smote_scaled = smote_scaled.fit_resample(
    X_train_scaled, y_train
)

# Entrenar, predecir y calcular métricas
def evaluar_modelo(nombre, modelo, X_train_fit, y_train_fit, X_test_eval):
    modelo.fit(X_train_fit, y_train_fit)
    proba = modelo.predict_proba(X_test_eval)[:, 1]
    predicciones = (proba >= UMBRAL_AJUSTADO).astype(int)

    return {
        'Modelo': nombre,
        'AUC-ROC': roc_auc_score(y_test, proba),
        'Accuracy': accuracy_score(y_test, predicciones),
        'Precision': precision_score(y_test, predicciones, zero_division=0),
        'Recall': recall_score(y_test, predicciones, zero_division=0),
        'F1-Score': f1_score(y_test, predicciones, zero_division=0),
    }

# Entrenar y evaluar los tres modelos
resultados = []

resultados.append(evaluar_modelo(
    'Random Forest',
    RandomForestClassifier(random_state=42),
    X_train_smote, y_train_smote, X_test
))

resultados.append(evaluar_modelo(
    'Regresión Logística',
    LogisticRegression(max_iter=1000, random_state=42),
    X_train_smote_scaled, y_train_smote_scaled, X_test_scaled
))

resultados.append(evaluar_modelo(
    'Gradient Boosting',
    GradientBoostingClassifier(random_state=42),
    X_train_smote, y_train_smote, X_test
))

# Tabla resumen
tabla_comparativa = pd.DataFrame(resultados).set_index('Modelo').round(3)

print(f"\n=== TABLA COMPARATIVA (umbral ajustado = {UMBRAL_AJUSTADO}) ===\n")
print(tabla_comparativa.to_string())

ruta_csv = CARPETA_RESULTADOS / 'tabla_comparativa_modelos.csv'
tabla_comparativa.to_csv(ruta_csv, encoding='utf-8-sig')
print(f"\nTabla guardada en: {ruta_csv}")

# Gráfico comparativo de barras
plt.figure(figsize=(9, 5.5))
tabla_comparativa.plot(kind='bar', ax=plt.gca(), colormap='viridis')
plt.title(f'Comparación de Modelos (umbral = {UMBRAL_AJUSTADO})')
plt.ylabel('Valor de la Métrica')
plt.xlabel('Modelo')
plt.xticks(rotation=0)
plt.ylim(0, 1.05)
plt.legend(loc='lower right', ncol=2, fontsize=8)
plt.tight_layout()
ruta_grafico = CARPETA_RESULTADOS / 'comparacion_modelos.png'
plt.savefig(ruta_grafico)
plt.show()
print(f"Gráfico guardado en: {ruta_grafico}")
