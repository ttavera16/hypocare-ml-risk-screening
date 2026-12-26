"""Modelo de comparación: Regresión Logística"""

import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from pathlib import Path
from sklearn.model_selection import train_test_split
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import classification_report, confusion_matrix, roc_auc_score, roc_curve
from imblearn.over_sampling import SMOTE

# Rutas automáticas
CARPETA_SCRIPT = Path(__file__).resolve().parent
CARPETA_PROYECTO = CARPETA_SCRIPT.parent
CARPETA_PROCESADA = CARPETA_PROYECTO / 'data' / 'procesada'
CARPETA_RESULTADOS = CARPETA_PROYECTO / 'data' / 'modelado_final'
CARPETA_RESULTADOS.mkdir(parents=True, exist_ok=True)

# Carga de datos
df = pd.read_csv(CARPETA_PROCESADA / 'dataset_hipotiroidismo_final_clean.csv')

# One-hot encoding para etnia
df = pd.get_dummies(df, columns=['etnia'], prefix='etnia')

X = df.drop(columns=['riesgo_hipotiroidismo', 'SEQN', 'ciclo'])
y = df['riesgo_hipotiroidismo']

X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, random_state=42, stratify=y
)

# Escalado
escalador = StandardScaler()
X_train_scaled = pd.DataFrame(
    escalador.fit_transform(X_train), columns=X_train.columns, index=X_train.index
)
X_test_scaled = pd.DataFrame(
    escalador.transform(X_test), columns=X_test.columns, index=X_test.index
)

# SMOTE sobre los datos de entrenamiento ya escalados
smote = SMOTE(random_state=42)
X_train_smote, y_train_smote = smote.fit_resample(X_train_scaled, y_train)

# Entrenamiento del modelo
modelo = LogisticRegression(max_iter=1000, random_state=42)
modelo.fit(X_train_smote, y_train_smote)

predicciones = modelo.predict(X_test_scaled)
proba = modelo.predict_proba(X_test_scaled)[:, 1]

# AUC-ROC
auc = roc_auc_score(y_test, proba)
print(f"\nAUC-ROC: {auc:.3f}")

# Umbral ajustado = 0.15
UMBRAL = 0.15
predicciones_umbral_ajustado = (proba >= UMBRAL).astype(int)

print(f"\n=== MATRIZ DE CONFUSIÓN (umbral ajustado = {UMBRAL}) ===")
print(confusion_matrix(y_test, predicciones_umbral_ajustado))
print(f"\n=== REPORTE DE CLASIFICACIÓN (umbral ajustado = {UMBRAL}) ===")
print(classification_report(y_test, predicciones_umbral_ajustado))

print("=== MATRIZ DE CONFUSIÓN (umbral por defecto = 0.5) ===")
print(confusion_matrix(y_test, predicciones))
print("\n=== REPORTE DE CLASIFICACIÓN (umbral por defecto = 0.5) ===")
print(classification_report(y_test, predicciones))

# Coeficientes
coeficientes = pd.Series(modelo.coef_[0], index=X.columns).sort_values()
print("\n=== COEFICIENTES DEL MODELO (ordenados) ===")
print(coeficientes)

plt.figure(figsize=(6, 4))
sns.heatmap(confusion_matrix(y_test, predicciones_umbral_ajustado), annot=True, fmt='d', cmap='Blues')
plt.title('Matriz de Confusión - Regresión Logística (umbral 0.15)')
plt.ylabel('Realidad')
plt.xlabel('Predicción')
plt.tight_layout()
plt.savefig(CARPETA_RESULTADOS / "matriz_confusion_logreg.png")
plt.show()

plt.figure(figsize=(8, 5))
top6 = coeficientes.reindex(coeficientes.abs().sort_values(ascending=False).head(6).index)
top6.sort_values().plot(kind='barh', color='teal')
plt.title('Top 6 Variables Predictoras (Coeficientes - Regresión Logística)')
plt.xlabel('Valor del Coeficiente')
plt.ylabel('Variable Clínica / Demográfica')
plt.tight_layout()
plt.savefig(CARPETA_RESULTADOS / "coeficientes_logreg.png")
plt.show()

# Curva ROC
fpr, tpr, _ = roc_curve(y_test, proba)
plt.figure(figsize=(6, 5))
plt.plot(fpr, tpr, label=f'AUC = {auc:.3f}', color='#4C72B0', linewidth=2)
plt.plot([0, 1], [0, 1], linestyle='--', color='gray', label='Modelo aleatorio')
plt.xlabel('Tasa de Falsos Positivos')
plt.ylabel('Tasa de Verdaderos Positivos (Recall)')
plt.title('Curva ROC - Regresión Logística')
plt.legend()
plt.tight_layout()
plt.savefig(CARPETA_RESULTADOS / "curva_roc_logreg.png")
plt.show()
