import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from pathlib import Path
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (classification_report, confusion_matrix,
                              roc_auc_score, roc_curve, precision_score,
                              recall_score, f1_score, accuracy_score)
from imblearn.over_sampling import SMOTE

sns.set_style('whitegrid')

# Rutas automáticas
CARPETA_SCRIPT = Path(__file__).resolve().parent
CARPETA_PROYECTO = CARPETA_SCRIPT.parent
CARPETA_PROCESADA = CARPETA_PROYECTO / 'data' / 'procesada'
CARPETA_MODELADO = CARPETA_PROYECTO / 'data' / 'modelado_final'
CARPETA_MODELADO.mkdir(parents=True, exist_ok=True)

UMBRAL_AJUSTADO = 0.15

# Carga y preparación de datos
df = pd.read_csv(CARPETA_PROCESADA / 'dataset_hipotiroidismo_final_clean.csv')

X = df.drop(columns=['riesgo_hipotiroidismo', 'SEQN', 'ciclo'])
y = df['riesgo_hipotiroidismo']

X = pd.get_dummies(X, columns=['etnia'], prefix='etnia')

print(f"Dataset cargado: {df.shape[0]} registros")
print(f"Variables predictoras (tras codificar etnia): {X.shape[1]} -> {list(X.columns)}")


# División 80% entrenamiento / 20% prueba
X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, random_state=42, stratify=y
)
print(f"\nTrain: {X_train.shape[0]} registros ({y_train.sum()} positivos)")
print(f"Test:  {X_test.shape[0]} registros ({y_test.sum()} positivos)")


# SMOTE solo sobre el conjunto de entrenamiento
smote = SMOTE(random_state=42)
X_train_smote, y_train_smote = smote.fit_resample(X_train, y_train)
print(f"\nDespués de SMOTE: {X_train_smote.shape[0]} registros "
      f"({(y_train_smote == 1).sum()} clase 1, {(y_train_smote == 0).sum()} clase 0)")


# Entrenar Random Forest
modelo = RandomForestClassifier(random_state=42)
modelo.fit(X_train_smote, y_train_smote)


# Predicciones y AUC-ROC
proba = modelo.predict_proba(X_test)[:, 1]
auc = roc_auc_score(y_test, proba)
fpr, tpr, thresholds = roc_curve(y_test, proba)
print(f"\nAUC-ROC: {auc:.3f}")

# Evaluación con ambos umbrales
def evaluar_en_umbral(umbral, etiqueta):
    pred = (proba >= umbral).astype(int)
    print(f"\n=== MATRIZ DE CONFUSIÓN ({etiqueta}, umbral = {umbral}) ===")
    print(confusion_matrix(y_test, pred))
    print(f"\n=== REPORTE DE CLASIFICACIÓN ({etiqueta}, umbral = {umbral}) ===")
    print(classification_report(y_test, pred, target_names=['Sin riesgo', 'Con riesgo'], zero_division=0))
    metricas = {
        'umbral': umbral,
        'etiqueta': etiqueta,
        'accuracy': round(accuracy_score(y_test, pred), 3),
        'precision_clase1': round(precision_score(y_test, pred, zero_division=0), 3),
        'recall_clase1': round(recall_score(y_test, pred, zero_division=0), 3),
        'f1_clase1': round(f1_score(y_test, pred, zero_division=0), 3),
        'auc_roc': round(auc, 3),
    }
    return metricas, pred


metricas_defecto, pred_defecto = evaluar_en_umbral(0.5, 'umbral por defecto')
metricas_ajustado, pred_ajustado = evaluar_en_umbral(UMBRAL_AJUSTADO, 'umbral ajustado')

tabla_comparativa = pd.DataFrame([metricas_defecto, metricas_ajustado])
print("\n=== TABLA COMPARATIVA: UMBRAL POR DEFECTO VS. UMBRAL AJUSTADO ===")
print(tabla_comparativa.to_string(index=False))
tabla_comparativa.to_csv(CARPETA_MODELADO / 'resultados_modelo_final.csv', index=False)


# Gráficos


plt.figure(figsize=(5, 4))
sns.heatmap(confusion_matrix(y_test, pred_defecto), annot=True, fmt='d', cmap='Blues',
            xticklabels=['Sin riesgo', 'Con riesgo'], yticklabels=['Sin riesgo', 'Con riesgo'])
plt.title('Matriz de Confusión - Umbral por defecto (0.50)')
plt.ylabel('Realidad')
plt.xlabel('Predicción')
plt.tight_layout()
plt.savefig(CARPETA_MODELADO / 'matriz_confusion_umbral_defecto.png', dpi=150)
plt.close()

plt.figure(figsize=(5, 4))
sns.heatmap(confusion_matrix(y_test, pred_ajustado), annot=True, fmt='d', cmap='Oranges',
            xticklabels=['Sin riesgo', 'Con riesgo'], yticklabels=['Sin riesgo', 'Con riesgo'])
plt.title(f'Matriz de Confusión - Umbral ajustado ({UMBRAL_AJUSTADO})')
plt.ylabel('Realidad')
plt.xlabel('Predicción')
plt.tight_layout()
plt.savefig(CARPETA_MODELADO / 'matriz_confusion_umbral_ajustado.png', dpi=150)
plt.close()

plt.figure(figsize=(8, 5))
importancias = pd.Series(modelo.feature_importances_, index=X.columns).nlargest(6)
importancias.sort_values().plot(kind='barh', color='teal')
plt.title('Top 6 Variables Predictoras (Feature Importance)')
plt.xlabel('Nivel de Importancia')
plt.ylabel('Variable Clínica / Demográfica')
plt.tight_layout()
plt.savefig(CARPETA_MODELADO / 'variables_predict.png', dpi=150)
plt.show()

idx_015 = (np.abs(thresholds - UMBRAL_AJUSTADO)).argmin()
idx_050 = (np.abs(thresholds - 0.5)).argmin()

plt.figure(figsize=(6.5, 5.5))
plt.plot(fpr, tpr, label=f'AUC = {auc:.3f}', color='#4C72B0', linewidth=2)
plt.plot([0, 1], [0, 1], linestyle='--', color='gray', label='Modelo aleatorio')
plt.scatter(fpr[idx_015], tpr[idx_015], color='#DD8452', s=100, zorder=5,
            label=f'Umbral = {UMBRAL_AJUSTADO} (Recall={tpr[idx_015]:.2f})')
plt.scatter(fpr[idx_050], tpr[idx_050], color='#4C72B0', s=100, zorder=5, marker='s',
            label='Umbral = 0.50 (por defecto)')
plt.xlabel('Tasa de Falsos Positivos')
plt.ylabel('Tasa de Verdaderos Positivos (Recall)')
plt.title('Curva ROC - Ubicación de los umbrales evaluados')
plt.legend(loc='lower right', fontsize=9)
plt.tight_layout()
plt.savefig(CARPETA_MODELADO / 'curva_roc_umbrales.png', dpi=150)
plt.close()

umbrales_prueba = np.arange(0.05, 0.55, 0.05)
precisions, recalls, f1s = [], [], []
for u in umbrales_prueba:
    pred_u = (proba >= u).astype(int)
    precisions.append(precision_score(y_test, pred_u, zero_division=0))
    recalls.append(recall_score(y_test, pred_u, zero_division=0))
    f1s.append(f1_score(y_test, pred_u, zero_division=0))

mejor_umbral = umbrales_prueba[int(np.argmax(f1s))]

plt.figure(figsize=(8, 5))
plt.plot(umbrales_prueba, precisions, marker='o', label='Precision', color='#C44E52')
plt.plot(umbrales_prueba, recalls, marker='o', label='Recall', color='#4C72B0')
plt.plot(umbrales_prueba, f1s, marker='o', label='F1-score', color='#55A868')
plt.axvline(x=UMBRAL_AJUSTADO, linestyle='--', color='gray', alpha=0.7,
            label=f'Umbral elegido ({UMBRAL_AJUSTADO})')
plt.xlabel('Umbral de decisión')
plt.ylabel('Valor de la métrica')
plt.title('Precision, Recall y F1-score según el umbral de decisión')
plt.legend()
plt.tight_layout()
plt.savefig(CARPETA_MODELADO / 'metricas_vs_umbral.png', dpi=150)
plt.close()

fig, axes = plt.subplots(1, 3, figsize=(12, 4))
datos = [
    (y_train.value_counts().sort_index(), 'Train original'),
    (y_train_smote.value_counts().sort_index(), 'Train + SMOTE'),
    (y_test.value_counts().sort_index(), 'Test'),
]
for ax, (conteo, titulo) in zip(axes, datos):
    conteo.plot(kind='bar', ax=ax, color=['#4C72B0', '#DD8452'])
    ax.set_xticks(range(len(conteo)))
    ax.set_xticklabels(['Sin riesgo', 'Con riesgo'], rotation=0)
    ax.set_title(titulo)
plt.tight_layout()
plt.savefig(CARPETA_MODELADO / 'balance_clases_smote.png', dpi=150)
plt.close()

# Resumen final en consola
print("\n=== TOP 10 VARIABLES MÁS IMPORTANTES ===")
print(importancias.sort_values(ascending=False).to_string())
print(f"\nVerificación automática del umbral óptimo por F1: {mejor_umbral:.2f} "
      f"(documentado/usado: {UMBRAL_AJUSTADO})")
print(f"\nGráficos guardados en: {CARPETA_MODELADO}")


fpr, tpr, _ = roc_curve(y_test, proba)
auc = roc_auc_score(y_test, proba)

plt.figure(figsize=(6, 5))
plt.plot(fpr, tpr, label=f'AUC = {auc:.3f}', color='#4C72B0', linewidth=2)
plt.plot([0, 1], [0, 1], linestyle='--', color='gray', label='Modelo aleatorio')
plt.xlabel('Tasa de Falsos Positivos')
plt.ylabel('Tasa de Verdaderos Positivos (Recall)')
plt.title('Curva ROC - Random Forest')
plt.legend()
plt.tight_layout()
plt.savefig(CARPETA_MODELADO / 'curva_roc-s7.png')
plt.show()