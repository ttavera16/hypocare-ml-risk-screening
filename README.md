# HypoCare

Machine-learning screening aid that estimates the risk of **subclinical hypothyroidism** in women aged 18–49, so clinics can decide who should get a confirmatory TSH + free T4 test first.

Built as a capstone project for the *Tecnólogo en Analítica y Ciencia de los Datos* program at ITLA (Dominican Republic, 2026).

> **Research prototype — not a diagnostic tool.** Results support, and never replace, clinical judgment.
>
> The app interface is in Spanish, since it was designed for clinics in the Dominican Republic.

![Screening panel](docs/screenshots/panel-tamizaje.png)

## Features

| Page | What it does |
|---|---|
| **Panel de tamizaje** | Screening dashboard: evaluated patients, referrals, pending lab results, a priority queue sorted by risk, risk-band distribution, and lab follow-up tracking. |
| **Explorador NHANES** | Explores the training population: min / median / max per variable, prevalence by NHANES cycle and ethnicity, and medians of positive vs. negative cases. |
| **Nuevo análisis** | Form to register a patient's clinical, metabolic and demographic indicators and get an instant risk estimate. |
| **Ver paciente** | Patient record with personal data, metabolic indicators, estimated probability and recommendations. |

<p>
  <img src="docs/screenshots/explorador-nhanes.png" width="49%" alt="NHANES explorer">
  <img src="docs/screenshots/nuevo-analisis.png" width="49%" alt="New analysis result">
</p>
<p>
  <img src="docs/screenshots/ficha-paciente.png" width="49%" alt="Patient record">
</p>

## Model

- **Data:** NHANES (CDC / NCHS) cycles 2007–2008, 2009–2010 and 2011–2012, filtered to non-pregnant women aged 18–49 not on thyroid medication → **2,261 records, 58 positive cases (2.6%)**.
- **Target:** TSH > 4.5 mIU/L with free T4 in the normal range (0.6–1.6 ng/dL). TSH and free T4 are excluded from the predictors to avoid leakage.
- **Predictors (16):** age, ethnicity (one-hot), income-to-poverty ratio, glucose, insulin, HbA1c, total cholesterol, HDL, LDL, triglycerides, BMI and waist circumference.
- **Algorithm:** Random Forest + SMOTE on the training split (80/20 stratified).
- **Decision threshold:** 0.15, chosen to favor sensitivity in a screening context.

| Model (threshold 0.15) | AUC-ROC | Accuracy | Precision | Recall | F1 |
|---|---|---|---|---|---|
| **Random Forest** (selected) | 0.607 | 77.7% | 5.1% | 41.7% | 0.090 |
| Logistic Regression | 0.639 | 34.7% | 3.6% | 91.7% | 0.069 |
| Gradient Boosting | 0.635 | 72.4% | 4.1% | 41.7% | 0.074 |

Discrimination is moderate (AUC 0.607) and the test set holds only 12 positive cases, so the model is intended as a first prioritization layer, not a diagnostic test.

## Tech stack

Python · pandas · scikit-learn · imbalanced-learn · Streamlit · SQLite

## Running locally

Requires Python 3.10+.

```bash
python -m venv .venv
# Windows (PowerShell)
.venv\Scripts\Activate.ps1
# macOS / Linux
source .venv/bin/activate

pip install -r requirements.txt
streamlit run scripts/app.py
```

Run the command from the project root so Streamlit picks up `.streamlit/config.toml`. The model is trained on startup from `data/procesada/dataset_hipotiroidismo_final_clean.csv`, and patients are stored in `data/base_datos/hipotiroidismo.db`.

### Rebuilding the data from scratch (optional)

1. Download the NHANES files (DEMO, THYROD, GLU, GHB, TCHOL, HDL, TRIGLY, BMX, RXQ_RX) for each cycle into `data/raw/2007-2008`, `data/raw/2009-2010` and `data/raw/2011-2012`.
2. `python scripts/preparacion_datos_final.py` — builds the clean dataset.
3. `python scripts/migrar_dataset.py` — rebuilds the SQLite database.

## Project structure

```
├── .streamlit/config.toml     Theme
├── data/
│   ├── procesada/             Clean dataset used for training
│   ├── base_datos/            SQLite database (patients + predictions)
│   └── modelado_final/        Evaluation charts and metrics
├── docs/screenshots/
└── scripts/
    ├── app.py                 Entry point
    ├── sidebar.py, styles.py  Navigation and visual design
    ├── tamizaje.py            Screening panel
    ├── explorador.py          NHANES explorer
    ├── registro.py            New analysis form
    ├── paciente.py            Patient record
    ├── modelo_utils.py        Training and prediction
    └── preparacion_datos_final.py, migrar_dataset.py, modelo_v4.py, ...
```

## Authors

Treisi Tavera Beltre · Nidia Odelaida De Jesús Guerrero · Joami Frías Castillo · Yordany Pérez Valdez

Advisor: Persio Martínez — Instituto Tecnológico de las Américas (ITLA)

## Data source

National Health and Nutrition Examination Survey (NHANES), National Center for Health Statistics, Centers for Disease Control and Prevention. Public domain.
