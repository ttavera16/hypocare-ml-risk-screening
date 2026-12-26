import sqlite3
from pathlib import Path

# Configuración de rutas
CARPETA_SCRIPT = Path(__file__).resolve().parent
CARPETA_PROYECTO = CARPETA_SCRIPT.parent
CARPETA_BASE_DATOS = CARPETA_PROYECTO / "data" / "base_datos"
CARPETA_BASE_DATOS.mkdir(parents=True, exist_ok=True)

RUTA_DB = CARPETA_BASE_DATOS / "hipotiroidismo.db"


def crear_tablas(ruta_db):
    conexion = sqlite3.connect(ruta_db)
    cursor = conexion.cursor()

    cursor.execute("PRAGMA foreign_keys = ON;")

    # Tabla pacientes
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS pacientes (
        id_paciente INTEGER PRIMARY KEY AUTOINCREMENT,
        seqn TEXT UNIQUE,
        ciclo TEXT,
        nombre TEXT,
        edad INTEGER NOT NULL,
        etnia TEXT NOT NULL,
        ratio_ingreso_pobreza REAL,
        glucosa REAL,
        insulina REAL,
        hba1c REAL,
        colesterol_total REAL,
        hdl REAL,
        ldl REAL,
        trigliceridos REAL,
        imc REAL,
        circunferencia_cintura REAL,
        fecha_registro TEXT DEFAULT CURRENT_TIMESTAMP
    );
    """)

    # Tabla predicciones
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS predicciones (
        id_prediccion INTEGER PRIMARY KEY AUTOINCREMENT,
        id_paciente INTEGER NOT NULL,
        fecha_evaluacion TEXT DEFAULT CURRENT_TIMESTAMP,
        probabilidad_riesgo REAL NOT NULL,
        clasificacion TEXT NOT NULL CHECK (clasificacion IN ('riesgo', 'no_riesgo')),
        version_modelo TEXT NOT NULL,
        FOREIGN KEY (id_paciente) REFERENCES pacientes(id_paciente)
    );
    """)

    conexion.commit()
    conexion.close()


if __name__ == "__main__":
    crear_tablas(RUTA_DB)
    print(f"Base de datos creada correctamente en: {RUTA_DB}")
