import time
import logging
from decimal import Decimal, InvalidOperation
from typing import Dict, Any

import pandas as pd
from django.db import transaction

from data_processor.models import DimProducto, DimCliente, DimTiempo, FactVenta

# Logger dedicado al motor ETL
logger = logging.getLogger(__name__)


class ETLError(Exception):
    """Excepción personalizada para errores críticos de estructura en el proceso ETL."""
    pass


class ETLProcessor:
    """
    Motor ETL para procesar archivos CSV de Ventas de Retail
    y poblar el Modelo Estrella (Star Schema) en MySQL.

    Fases:
        1. EXTRACT  — Lectura y validación de columnas del CSV.
        2. TRANSFORM — Limpieza, normalización y descarte de filas inválidas.
        3. LOAD      — Inserción con integridad referencial (get_or_create + bulk_create).
    """

    REQUIRED_COLUMNS = [
        'fecha', 'cliente_nombre', 'comuna', 'segmento',
        'producto_nombre', 'categoria', 'marca',
        'precio_base', 'cantidad', 'precio_unitario',
    ]

    def __init__(self, file_path: str):
        self.file_path = file_path

        # Diccionario de métricas que se retornará al View y guardará en sesión
        self.metrics: Dict[str, Any] = {
            'tiempo_ejecucion': 0.0,
            'total_filas': 0,
            'filas_exitosas': 0,
            'filas_erroneas': 0,
            'filas_descartadas_nulos': 0,      # Filas descartadas por campos críticos nulos
            'filas_descartadas_negativas': 0,  # Filas descartadas por cantidad <= 0
            'filas_corregidas': 0,             # Filas que tuvieron imputación (cliente genérico)
            'filas_duplicadas': 0,             # Duplicados eliminados
            'porcentaje_calidad': 0.0,
        }

    # ──────────────────────────────────────────────────────────────
    # ORQUESTADOR PRINCIPAL
    # ──────────────────────────────────────────────────────────────

    def process(self) -> Dict[str, Any]:
        """
        Orquesta el proceso ETL completo: Extract → Transform → Load.
        Retorna un diccionario detallado de métricas listo para la sesión.
        """
        start_time = time.time()

        try:
            # 1. EXTRACT
            logger.info("ETL — EXTRACT: Leyendo archivo CSV: %s", self.file_path)
            df = self._extract()
            self.metrics['total_filas'] = len(df)
            print(f"[ETL] Iniciando carga de {len(df)} registros")

            # 2. TRANSFORM
            logger.info("ETL — TRANSFORM: Iniciando limpieza de %d filas.", len(df))
            df_clean = self._transform(df)
            logger.info("ETL — TRANSFORM: %d filas válidas tras limpieza.", len(df_clean))

            # 3. LOAD
            logger.info("ETL — LOAD: Insertando %d registros al Data Warehouse.", len(df_clean))
            self._load(df_clean)

        except ETLError:
            # Errores estructurales se propagan tal cual para que el View los capture
            raise

        except Exception as exc:
            logger.exception("ETL — ERROR CRÍTICO inesperado: %s", exc)
            raise

        finally:
            elapsed = round(time.time() - start_time, 2)
            self.metrics['tiempo_ejecucion'] = elapsed
            print(f"[ETL] Finalizado en {elapsed} segundos")

            total = self.metrics['total_filas']
            exitosas = self.metrics['filas_exitosas']
            self.metrics['porcentaje_calidad'] = (
                round((exitosas / total) * 100, 2) if total > 0 else 0.0
            )
            logger.info(
                "ETL — COMPLETADO en %.2fs | Calidad: %.2f%%",
                elapsed, self.metrics['porcentaje_calidad'],
            )

        return self.metrics

    # ──────────────────────────────────────────────────────────────
    # FASE 1: EXTRACT
    # ──────────────────────────────────────────────────────────────

    def _extract(self) -> pd.DataFrame:
        """
        [E]xtract: Lee el CSV validando su existencia y estructura de columnas obligatorias.
        Lanza ETLError si el archivo no existe o faltan columnas requeridas.
        """
        try:
            df = pd.read_csv(self.file_path, dtype=str)  # Leer todo como str; conversiones en Transform
        except FileNotFoundError:
            raise ETLError(f"Archivo no encontrado: {self.file_path}")
        except Exception as exc:
            raise ETLError(f"Error al leer el archivo CSV: {exc}")

        # Validación estricta de columnas
        missing_cols = [c for c in self.REQUIRED_COLUMNS if c not in df.columns]
        if missing_cols:
            raise ETLError(f"Faltan columnas requeridas en el CSV: {', '.join(missing_cols)}")

        return df

    # ──────────────────────────────────────────────────────────────
    # FASE 2: TRANSFORM
    # ──────────────────────────────────────────────────────────────

    def _transform(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        [T]ransform: Aplica las reglas de calidad de datos:

        Limpieza
        ─────────
        • Elimina duplicados exactos.
        • Descarta filas sin producto_nombre o cantidad (campos críticos).
        • Imputa cliente_nombre faltante con "CLIENTE GENÉRICO".

        Normalización
        ─────────────
        • producto_nombre, categoria y comuna → MAYÚSCULAS (evita duplicados lógicos).
        • segmento, marca → strip() de espacios.

        Conversión de Tipos
        ───────────────────
        • Valores monetarios → Decimal (vía float intermedio).
        • fecha → objeto date de Python.
        • cantidad → int (validado > 0).

        Lógica de Negocio
        ─────────────────
        • Descarta registros con cantidad <= 0 y los contabiliza.
        """

        # ── LIMPIEZA ──────────────────────────────────────────────

        # Duplicados exactos
        before_dedup = len(df)
        df = df.drop_duplicates()
        self.metrics['filas_duplicadas'] = before_dedup - len(df)

        # Descartar filas con campos CRÍTICOS nulos o vacíos
        # producto_nombre y cantidad son indispensables para la transacción
        df['producto_nombre'] = df['producto_nombre'].str.strip()
        df['cantidad'] = df['cantidad'].str.strip()

        before_nulos = len(df)
        df = df[
            df['producto_nombre'].notna() & (df['producto_nombre'] != '') &
            df['cantidad'].notna()        & (df['cantidad'] != '')
        ]
        self.metrics['filas_descartadas_nulos'] = before_nulos - len(df)

        # Imputar cliente_nombre con "CLIENTE GENÉRICO" cuando esté ausente
        clientes_faltantes = df['cliente_nombre'].isna() | (df['cliente_nombre'].str.strip() == '')
        df.loc[clientes_faltantes, 'cliente_nombre'] = 'CLIENTE GENÉRICO'
        self.metrics['filas_corregidas'] = int(clientes_faltantes.sum())

        # Rellenar otros campos opcionales con valor neutro
        optional_defaults = {
            'comuna': 'SIN ESPECIFICAR',
            'segmento': 'Sin especificar',
            'marca': 'Sin especificar',
            'categoria': 'SIN CATEGORÍA',
        }
        for col, default in optional_defaults.items():
            df[col] = df[col].fillna(default).str.strip()
            df[col] = df[col].replace('', default)

        # ── NORMALIZACIÓN ──────────────────────────────────────────

        # MAYÚSCULAS estrictas en dimensiones textuales clave
        df['producto_nombre'] = df['producto_nombre'].str.upper().str.strip()
        df['categoria']       = df['categoria'].str.upper().str.strip()
        df['comuna']          = df['comuna'].str.upper().str.strip()
        df['cliente_nombre']  = df['cliente_nombre'].str.upper().str.strip()

        # ── CONVERSIÓN DE TIPOS ────────────────────────────────────

        # Valores monetarios → numérico (errores quedan NaN)
        df['precio_base']     = pd.to_numeric(df['precio_base'],     errors='coerce')
        df['precio_unitario'] = pd.to_numeric(df['precio_unitario'], errors='coerce')

        # Cantidad → numérico (errores quedan NaN)
        df['cantidad'] = pd.to_numeric(df['cantidad'], errors='coerce')

        # Fecha → datetime (errores quedan NaT)
        df['fecha'] = pd.to_datetime(df['fecha'], errors='coerce')

        # ── VALIDACIÓN FINAL Y LÓGICA DE NEGOCIO ──────────────────

        # Máscara de filas completamente válidas con tipos correctos
        valid_mask = (
            df['fecha'].notna() &
            df['precio_base'].notna() &
            df['precio_unitario'].notna() &
            df['cantidad'].notna() &
            (df['cantidad'] > 0)        # Regla de negocio: cantidad debe ser positiva
        )

        # Contabilizar descartadas por cantidad <= 0 (lógica de negocio)
        negativas_mask = df['cantidad'].notna() & (df['cantidad'] <= 0)
        self.metrics['filas_descartadas_negativas'] = int(negativas_mask.sum())

        df_clean = df[valid_mask].copy()

        # Total de filas erróneas = todo lo que no llegó a ser válido
        self.metrics['filas_erroneas'] = self.metrics['total_filas'] - len(df_clean)

        return df_clean

    # ──────────────────────────────────────────────────────────────
    # FASE 3: LOAD
    # ──────────────────────────────────────────────────────────────

    def _load(self, df: pd.DataFrame) -> None:
        """
        [L]oad: Carga los datos transformados en el Modelo Estrella de Django / MySQL.

        Estrategia:
        • Dimensiones (DimProducto, DimCliente, DimTiempo): get_or_create garantiza
          que no se dupliquen registros maestros entre cargas sucesivas.
        • Hechos (FactVenta): bulk_create al final para minimizar round-trips a MySQL.
        • Todo ocurre dentro de una transacción atómica para preservar consistencia.
        """
        fact_ventas_to_create = []

        try:
            with transaction.atomic():
                for _, row in df.iterrows():

                    # ── Dimensión Producto ─────────────────────────────────────
                    # La clave de unicidad es el nombre (ya en MAYÚSCULAS)
                    dim_producto, _ = DimProducto.objects.get_or_create(
                        nombre=row['producto_nombre'],
                        defaults={
                            'categoria':   row['categoria'],
                            'marca':       str(row['marca']).strip(),
                            'precio_base': self._to_decimal(row['precio_base']),
                        }
                    )

                    # ── Dimensión Cliente ──────────────────────────────────────
                    # La clave de unicidad es el nombre completo (en MAYÚSCULAS)
                    dim_cliente, _ = DimCliente.objects.get_or_create(
                        nombre_completo=row['cliente_nombre'],
                        defaults={
                            'comuna':    row['comuna'],
                            'segmento':  str(row['segmento']).strip(),
                        }
                    )

                    # ── Dimensión Tiempo ───────────────────────────────────────
                    # La clave de unicidad es la fecha (unique=True en el modelo)
                    fecha_date = row['fecha'].date()  # Convertir Timestamp → date de Python
                    dim_tiempo, _ = DimTiempo.objects.get_or_create(
                        fecha=fecha_date,
                        defaults={
                            'dia':       fecha_date.day,
                            'mes':       fecha_date.month,
                            'anio':      fecha_date.year,
                            'trimestre': ((fecha_date.month - 1) // 3) + 1,
                        }
                    )

                    # ── Preparar Hecho ─────────────────────────────────────────
                    precio_u  = self._to_decimal(row['precio_unitario'])
                    cantidad  = int(row['cantidad'])
                    total     = precio_u * Decimal(cantidad)

                    fact_ventas_to_create.append(
                        FactVenta(
                            producto=dim_producto,
                            cliente=dim_cliente,
                            tiempo=dim_tiempo,
                            cantidad=cantidad,
                            precio_unitario=precio_u,
                            total_monto=total,
                        )
                    )

                # ── Inserción masiva optimizada ────────────────────────────────
                # bulk_create envía un único INSERT con todos los registros válidos,
                # reduciendo drásticamente el tráfico hacia MySQL.
                if fact_ventas_to_create:
                    FactVenta.objects.bulk_create(fact_ventas_to_create)

                self.metrics['filas_exitosas'] = len(fact_ventas_to_create)
                
        except Exception as exc:
            # Capturamos fallos en BD y propagamos como ETLError.
            # transaction.atomic() ya se encarga del rollback automático, previniendo datos a medias.
            logger.error("Fallo durante la carga en Base de Datos (Rollback ejecutado): %s", exc)
            raise ETLError(f"Error de base de datos durante la inserción masiva (rollback automático aplicado): {exc}")

    # ──────────────────────────────────────────────────────────────
    # UTILIDADES INTERNAS
    # ──────────────────────────────────────────────────────────────

    @staticmethod
    def _to_decimal(value) -> Decimal:
        """
        Convierte un valor numérico (float/str/int) a Decimal de Python.
        Retorna Decimal('0.00') si la conversión falla, evitando excepciones en _load.
        """
        try:
            return Decimal(str(value)).quantize(Decimal('0.01'))
        except (InvalidOperation, TypeError, ValueError):
            return Decimal('0.00')
