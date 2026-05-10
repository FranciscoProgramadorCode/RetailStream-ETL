# 🚀 RetailStream ETL — Data Architecture Platform

> **Motor ETL profesional** para transformar archivos CSV de ventas retail en un **Modelo Estrella** estructurado, con dashboard analítico en tiempo real.

![Django](https://img.shields.io/badge/Django-4.2-0b1120?style=for-the-badge&logo=django&logoColor=00f2ff)
![Python](https://img.shields.io/badge/Python-3.13-0b1120?style=for-the-badge&logo=python&logoColor=00f2ff)
![MySQL](https://img.shields.io/badge/MySQL-8.0-0b1120?style=for-the-badge&logo=mysql&logoColor=00f2ff)
![Pandas](https://img.shields.io/badge/Pandas-ETL-0b1120?style=for-the-badge&logo=pandas&logoColor=7000ff)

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
│         Modelo Estrella (MySQL)         │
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
- 🧹 **Limpieza de datos** automática: nulos, duplicados, formatos
- 📊 **Dashboard Dark Premium** con 4 gráficos interactivos (Chart.js)
- 🗃️ **Data Warehouse** con tabla FactVenta consultable
- 💬 **Feedback en tiempo real** con métricas de calidad ETL
- 🎨 **UI inspirada en Databricks/Snowflake** — Dark Mode con acentos cyan/violeta

---

## 🛠️ Stack Tecnológico

| Capa | Tecnología |
|---|---|
| Backend | Python 3.13 + Django 4.2 |
| Base de Datos | MySQL 8.0 |
| Motor ETL | Pandas |
| Frontend | Bootstrap 5 + Chart.js + FontAwesome 6 |
| Estilos | CSS Custom (Design System Dark Premium) |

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

### 4. Configurar la base de datos MySQL

Crea una base de datos en MySQL y configura tus credenciales en `core/settings.py`:

```python
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.mysql',
        'NAME': 'retailstream_db',   # nombre de tu BD
        'USER': 'tu_usuario',
        'PASSWORD': 'tu_password',
        'HOST': 'localhost',
        'PORT': '3306',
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
│   ├── views.py                 # Vistas: upload, dashboard, warehouse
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

| Columna | Tipo | Descripción |
|---|---|---|
| `fecha` | date (YYYY-MM-DD) | Fecha de la transacción |
| `cliente_nombre` | string | Nombre completo del cliente |
| `comuna` | string | Ubicación del cliente |
| `segmento` | string | Segmento de mercado |
| `producto_nombre` | string | Nombre del producto |
| `categoria` | string | Categoría del producto |
| `marca` | string | Marca del producto |
| `precio_base` | decimal | Precio base unitario |
| `cantidad` | integer | Cantidad vendida |
| `precio_unitario` | decimal | Precio de venta real |

**Ejemplo:**
```csv
fecha,cliente_nombre,comuna,segmento,producto_nombre,categoria,marca,precio_base,cantidad,precio_unitario
2024-01-15,Juan Pérez,Santiago,Retail,Laptop Pro,Electrónica,TechBrand,500000,2,550000
```

---

## 🔄 Flujo de Uso

1. **Subir** → Navega a `/upload/` y selecciona tu archivo `.csv`
2. **Validar** → El sistema detecta errores de estructura automáticamente
3. **Procesar** → El motor ETL limpia, transforma e inserta en MySQL
4. **Analizar** → El Dashboard muestra KPIs y gráficos de los datos cargados
5. **Explorar** → Consulta el historial completo en `/warehouse/`

---

## 📈 Métricas del ETL

Tras cada carga, el sistema reporta:

- ✅ Total de filas leídas
- 🟢 Registros insertados exitosamente
- 🔴 Registros descartados por error
- 🔧 Filas corregidas (nulos imputados / duplicados eliminados)
- ⏱️ Tiempo total de ejecución del pipeline

---

## 👨‍💻 Autor

**Francisco** — [@FranciscoProgramadorCode](https://github.com/FranciscoProgramadorCode)

---

## 📄 Licencia

Este proyecto está bajo la Licencia MIT.
