# 🚀 RetailStream ETL — Data Architecture Platform

> **Motor ETL profesional** para transformar archivos CSV de ventas retail en un **Modelo Estrella** estructurado, con dashboard analítico en tiempo real.

![Django](https://img.shields.io/badge/Django-5.2-0b1120?style=for-the-badge&logo=django&logoColor=00f2ff)
![Python](https://img.shields.io/badge/Python-3.13-0b1120?style=for-the-badge&logo=python&logoColor=00f2ff)
![MariaDB](https://img.shields.io/badge/MariaDB-11.4_LTS-0b1120?style=for-the-badge&logo=mariadb&logoColor=00f2ff)
![Pandas](https://img.shields.io/badge/Pandas-2.3-0b1120?style=for-the-badge&logo=pandas&logoColor=7000ff)

---

## 📐 Arquitectura del Sistema

```
CSV File Upload
      │
      ▼
┌─────────────────────────────────────────┐
│           ETLProcessor (Motor)          │
│  ┌─────────┐  ┌──────────┐  ┌───────┐  │
│  │ Extract │→ │Transform │→ │  Load │  │
│  │ Pandas  │  │ Validate │  │  ORM  │  │
│  └─────────┘  └──────────┘  └───────┘  │
└─────────────────────────────────────────┘
      │
      ▼
┌─────────────────────────────────────────┐
│      Modelo Estrella (MariaDB 11.4)     │
│                                         │
│  DimProducto ──┐                        │
│  DimCliente  ──┼──→  FactVenta          │
│  DimTiempo   ──┘                        │
└─────────────────────────────────────────┘
      │
      ▼
 Dashboard Analítico (Chart.js)
```

---

## ✨ Características

- 📤 **Carga de CSV** con validación de estructura y extensión
- 🔄 **Pipeline ETL** completo: Extract → Transform → Load
- 🌟 **Modelo Estrella** con dimensiones de Producto, Cliente y Tiempo
- 🧹 **Limpieza de datos** avanzada: normalización a MAYÚSCULAS, imputación de nulos, descarte de negativos
- 📊 **Dashboard Dark Premium** con 4 gráficos interactivos (Chart.js)
- 🗃️ **Data Warehouse** con tabla FactVenta consultable
- 💬 **Feedback en tiempo real** con métricas granulares de calidad ETL
- 🎨 **UI inspirada en Databricks/Snowflake** — Dark Mode con acentos cyan/violeta

---

## 🛠️ Stack Tecnológico

| Capa | Tecnología | Versión |
|---|---|---|
| Backend | Python + Django | 3.13 / 5.2.8 |
| Base de Datos | MariaDB LTS | 11.4.5 |
| Driver BD | mysqlclient | 2.2.8 |
| Motor ETL | Pandas | 2.3.3 |
| Frontend | Bootstrap 5 + Chart.js + FontAwesome 6 | — |
| Estilos | CSS Custom (Design System Dark Premium) | — |

---

## 📦 Instalación y Configuración

### 1. Clonar el repositorio

```bash
git clone https://github.com/FranciscoProgramadorCode/RetailStream-ETL.git
cd RetailStream-ETL
```

### 2. Crear y activar el entorno virtual

```bash
# Windows
python -m venv venv
venv\Scripts\activate

# Linux / macOS
python3 -m venv venv
source venv/bin/activate
```

### 3. Instalar dependencias

```bash
pip install -r requirements.txt
```

### 4. Instalar y configurar MariaDB 11.4 LTS

> ⚠️ Se requiere **MariaDB 10.5+** o **MySQL 8.0+**. Se recomienda [MariaDB 11.4 LTS](https://mariadb.org/download/).

Crea la base de datos y configura tus credenciales en `core/settings.py`:

```sql
CREATE DATABASE db_arquitectura_datos CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

```python
# core/settings.py
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.mysql',
        'NAME': 'db_arquitectura_datos',
        'USER': 'root',
        'PASSWORD': 'tu_password',
        'HOST': 'localhost',
        'PORT': '3306',       # Cambiar si usas un puerto distinto (ej: 3308)
    }
}
```

### 5. Aplicar migraciones

```bash
python manage.py migrate
```

### 6. Iniciar el servidor de desarrollo

```bash
python manage.py runserver
```

Abre tu navegador en: **http://127.0.0.1:8000/**

---

## 🗂️ Estructura del Proyecto

```
RetailStream-ETL/
│
├── core/                        # Configuración principal Django
│   ├── settings.py              # Variables de entorno y BD
│   └── urls.py                  # Rutas principales
│
├── data_processor/              # App principal
│   ├── models.py                # Modelo Estrella (DimProducto, DimCliente, etc.)
│   ├── views.py                 # Vistas: upload, dashboard, quality, warehouse
│   ├── urls.py                  # Rutas de la app
│   ├── services/
│   │   └── etl_engine.py        # 🧠 Motor ETL (ETLProcessor)
│   ├── migrations/              # Migraciones de BD
│   └── templates/
│       ├── base.html            # Layout base con Sidebar Dark
│       ├── dashboard.html       # Dashboard con 4 gráficos Chart.js
│       ├── upload.html          # Formulario de carga CSV
│       ├── check_quality.html   # Reporte de calidad ETL
│       └── warehouse.html       # Tabla completa FactVenta
│
├── static/
│   └── css/
│       └── style.css            # Design System Dark Premium
│
├── requirements.txt
├── manage.py
└── .gitignore
```

---

## 📊 Formato del CSV Requerido

El archivo CSV debe contener **exactamente** estas columnas:

| Columna | Tipo | Descripción | Obligatorio |
|---|---|---|---|
| `fecha` | date (YYYY-MM-DD) | Fecha de la transacción | ✅ |
| `cliente_nombre` | string | Nombre completo del cliente | ⚠️ Se imputa como "CLIENTE GENÉRICO" si falta |
| `comuna` | string | Ubicación del cliente | ❌ |
| `segmento` | string | Segmento de mercado | ❌ |
| `producto_nombre` | string | Nombre del producto | ✅ |
| `categoria` | string | Categoría del producto | ❌ |
| `marca` | string | Marca del producto | ❌ |
| `precio_base` | decimal | Precio base unitario | ✅ |
| `cantidad` | integer | Cantidad vendida (debe ser > 0) | ✅ |
| `precio_unitario` | decimal | Precio de venta real | ✅ |

**Ejemplo:**
```csv
fecha,cliente_nombre,comuna,segmento,producto_nombre,categoria,marca,precio_base,cantidad,precio_unitario
2024-01-15,Juan Pérez,Santiago,Retail,Laptop Pro,Electrónica,TechBrand,500000,2,550000
2024-01-16,,Valparaíso,B2B,Mouse Inalámbrico,Periféricos,LogiMax,15000,5,17000
```

---

## 🔄 Flujo de Uso

1. **Subir** → Navega a `/upload/` y selecciona tu archivo `.csv`
2. **Validar** → El sistema detecta errores de estructura automáticamente
3. **Procesar** → El motor ETL limpia, transforma e inserta en MariaDB
4. **Analizar** → El Dashboard muestra KPIs y gráficos de los datos cargados
5. **Explorar** → Consulta el historial completo en `/warehouse/`

---

## 📈 Métricas del ETL

Tras cada carga, el sistema reporta en sesión (`request.session['etl_metrics']`):

| Métrica | Descripción |
|---|---|
| `total_filas` | Total de filas leídas del CSV |
| `filas_exitosas` | Registros insertados en FactVenta |
| `filas_erroneas` | Total de filas descartadas |
| `filas_duplicadas` | Duplicados exactos eliminados |
| `filas_descartadas_nulos` | Filas sin producto_nombre o cantidad |
| `filas_descartadas_negativas` | Filas con cantidad ≤ 0 (regla de negocio) |
| `filas_corregidas` | Filas con cliente_nombre imputado como "CLIENTE GENÉRICO" |
| `tiempo_ejecucion` | Duración total del pipeline en segundos |
| `porcentaje_calidad` | `(filas_exitosas / total_filas) × 100` |

---

## 🧹 Reglas de Calidad de Datos

| Regla | Comportamiento |
|---|---|
| `producto_nombre` vacío | ❌ Fila descartada |
| `cantidad` vacía o no numérica | ❌ Fila descartada |
| `cantidad` ≤ 0 | ❌ Fila descartada (lógica de negocio) |
| `cliente_nombre` vacío | ⚠️ Imputado como **"CLIENTE GENÉRICO"** |
| `producto_nombre`, `categoria`, `comuna` | 🔠 Guardados siempre en **MAYÚSCULAS** |
| Valores monetarios | 🔢 Convertidos a `Decimal` con 2 decimales |
| Fechas | 📅 Convertidas a objeto `date` de Python |

---

## 👨‍💻 Autor

**Francisco** — [@FranciscoProgramadorCode](https://github.com/FranciscoProgramadorCode)

---

## 📄 Licencia

Este proyecto está bajo la Licencia MIT.
