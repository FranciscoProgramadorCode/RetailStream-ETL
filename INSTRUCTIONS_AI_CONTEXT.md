# PROYECTO: ARQUITECTURA DE DATOS - EVALUACIÓN N3 (INACAP)

## 1. CONTEXTO Y OBJETIVO
[cite_start]Desarrollar un sistema web funcional en **Django** que actúe como una solución profesional de procesamiento de datos[cite: 9, 40]. [cite_start]El sistema debe cargar un archivo CSV, aplicar procesos ETL, almacenar la información en un **Modelo Estrella** en MySQL y presentar resultados en un Dashboard[cite: 9, 62, 65].

- [cite_start]**Asignatura:** Arquitectura y Almacenamiento de Datos (TI3V51)[cite: 3, 6].
- [cite_start]**Sede:** Curicó[cite: 3].
- [cite_start]**Meta:** Demostrar que el proyecto es una herramienta empresarial real, no solo una tarea.

---

## 2. REGLAS DE ORO PARA LA IA (INSTRUCTIONS)
Para asegurar la nota máxima, la IA debe seguir estas directrices estrictas:

- **Arquitectura Profesional:** No mezclar lógica de negocio con vistas. [cite_start]Separar el motor ETL en un módulo independiente (`services/etl_engine.py`)[cite: 91, 95].
- [cite_start]**Modelo Estrella Obligatorio:** Diseñar la base de datos con una Tabla de Hechos (Fact) y Tablas de Dimensión (Dim)[cite: 92, 93].
- **Tipado Correcto:** No guardar todo como texto. [cite_start]Usar `DateField`, `EmailField`, `DecimalField` y `ForeignKey` según corresponda[cite: 96].
- **Métricas de Eficiencia:** El sistema debe calcular:
    - [cite_start]Tiempo total de procesamiento.
    - [cite_start]% de registros corregidos vs. eliminados.
    - [cite_start]Detalle de errores detectados[cite: 69].
- [cite_start]**Optimización:** Utilizar `bulk_create` para persistencia masiva en lugar de guardados individuales.
- [cite_start]**Validación de CSV:** Validar nombres de columnas y tipos de datos antes de iniciar el proceso.

---

## 3. ARQUITECTURA TÉCNICA
- **Backend:** Django 5.x.
- [cite_start]**Base de Datos:** MySQL (con relaciones e integridad referencial)[cite: 62, 64].
- [cite_start]**Frontend:** Django Templates + Bootstrap + Chart.js (mínimo 2 gráficos).
- [cite_start]**Módulo ETL:** Lógica de limpieza (nulos, duplicados, normalización y corrección de formatos) [cite: 53-58, 96].

---

## 4. ESTRUCTURA DE DIRECTORIOS SUGERIDA
```text
proyecto_n3/
├── core/                   # Configuración del proyecto Django
├── data_processor/         # App principal del sistema
│   ├── services/
│   │   ├── etl_engine.py   # Lógica de limpieza y transformación (ETL)
│   │   └── metrics_calc.py # Lógica para KPIs y métricas de calidad
│   ├── models.py           # Modelos Estrella (Fact y Dimensions)
│   ├── views.py            # Orquestación de procesos
│   ├── templates/          # upload.html y dashboard.html
│   └── urls.py
├── media/                  # Carpeta para archivos CSV subidos
├── static/                 # Recursos (CSS, JS, Chart.js)
├── manage.py
└── requirements.txt