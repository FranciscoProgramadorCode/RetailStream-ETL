import time
import pandas as pd
from typing import Dict, Any
from django.db import transaction
from data_processor.models import DimProducto, DimCliente, DimTiempo, FactVenta

class ETLError(Exception):
    """Excepción personalizada para errores críticos de estructura en el proceso ETL."""
    pass

class ETLProcessor:
    """
    Motor ETL para procesar archivos CSV de Ventas de Retail 
    y poblar el Modelo Estrella.
    """
    
    def __init__(self, file_path: str):
        self.file_path = file_path
        self.required_columns = [
            'fecha', 'cliente_nombre', 'comuna', 'segmento', 
            'producto_nombre', 'categoria', 'marca', 
            'precio_base', 'cantidad', 'precio_unitario'
        ]
        
        # Diccionario para almacenar las métricas de eficiencia solicitadas
        self.metrics = {
            'tiempo_ejecucion': 0.0,
            'total_filas': 0,
            'filas_exitosas': 0,
            'filas_erroneas': 0,
            'filas_corregidas': 0, 
            'porcentaje_calidad': 0.0
        }

    def process(self) -> Dict[str, Any]:
        """
        Método principal que orquesta el proceso ETL (Extract, Transform, Load).
        Retorna las métricas finales del proceso.
        """
        start_time = time.time()
        
        try:
            # 1. EXTRACT
            df = self._extract()
            self.metrics['total_filas'] = len(df)
            
            # 2. TRANSFORM
            df_clean = self._transform(df)
            
            # 3. LOAD
            self._load(df_clean)
            
        except Exception as e:
            # Si ocurre un error mayor (como archivo no encontrado o faltan columnas), lo propagamos.
            raise e
        finally:
            end_time = time.time()
            self.metrics['tiempo_ejecucion'] = round(end_time - start_time, 2)
            
            totales = self.metrics['total_filas']
            exitosas = self.metrics['filas_exitosas']
            
            # Calcular porcentaje de calidad si existen filas
            if totales > 0:
                calidad = (exitosas / totales) * 100
                self.metrics['porcentaje_calidad'] = round(calidad, 2)
                
        return self.metrics

    def _extract(self) -> pd.DataFrame:
        """
        [E]xtract: Lee el archivo CSV validando su existencia y estructura de columnas.
        """
        try:
            df = pd.read_csv(self.file_path)
        except Exception as e:
            raise ETLError(f"Error al leer el archivo CSV: {str(e)}")
            
        # Validación estricta de columnas
        missing_cols = [col for col in self.required_columns if col not in df.columns]
        if missing_cols:
            raise ETLError(f"Faltan columnas requeridas en el CSV: {', '.join(missing_cols)}")
            
        return df

    def _transform(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        [T]ransform: Limpia, normaliza y detecta errores en los datos extraídos.
        """
        initial_len = len(df)
        
        # Eliminar filas completamente idénticas (Duplicados)
        df = df.drop_duplicates()
        
        # Eliminar nulos en campos críticos
        df = df.dropna(subset=['producto_nombre', 'cantidad'])
        
        # Rellenar nulos en el resto de los campos con "No especificado"
        fill_values = {
            'comuna': 'No especificado',
            'segmento': 'No especificado',
            'marca': 'No especificado',
            'categoria': 'No especificado',
            'cliente_nombre': 'No especificado'
        }
        df = df.fillna(value=fill_values)
        
        # Guardamos la cantidad de filas que "corregimos" imputando nulos o borrando duplicados (aproximado visualmente)
        self.metrics['filas_corregidas'] = initial_len - len(df)
        
        # Normalización: Estandarizar textos a Mayúsculas
        df['producto_nombre'] = df['producto_nombre'].astype(str).str.upper()
        df['categoria'] = df['categoria'].astype(str).str.upper()
        
        # Formatos: Convertir precios y cantidades a numéricos, fallos se vuelven NaN
        df['precio_base'] = pd.to_numeric(df['precio_base'], errors='coerce')
        df['precio_unitario'] = pd.to_numeric(df['precio_unitario'], errors='coerce')
        df['cantidad'] = pd.to_numeric(df['cantidad'], errors='coerce')
        
        # Fechas: Convertir a datetime, fechas inválidas se vuelven NaT (Not a Time)
        df['fecha'] = pd.to_datetime(df['fecha'], errors='coerce')
        
        # Detección de Errores Final: 
        # Conservar solo los registros que lograron convertirse bien y tienen cantidades válidas (> 0)
        valid_mask = (
            df['fecha'].notna() & 
            df['precio_base'].notna() & 
            df['precio_unitario'].notna() & 
            df['cantidad'].notna() & 
            (df['cantidad'] > 0)
        )
        
        df_clean = df[valid_mask].copy()
        
        # Calcular exactamente cuántas se descartaron en total por problemas
        self.metrics['filas_erroneas'] = initial_len - len(df_clean)
        
        return df_clean

    def _load(self, df: pd.DataFrame) -> None:
        """
        [L]oad: Carga los datos normalizados en el Modelo Estrella de Django.
        Utiliza get_or_create para dimensiones y bulk_create para la tabla de hechos.
        """
        fact_ventas_to_create = []
        
        # Ejecutar en una transacción atómica para preservar la integridad referencial
        with transaction.atomic():
            for index, row in df.iterrows():
                
                # 1. Poblar DimProducto
                dim_producto, _ = DimProducto.objects.get_or_create(
                    nombre=row['producto_nombre'],
                    defaults={
                        'categoria': row['categoria'],
                        'marca': row['marca'],
                        'precio_base': row['precio_base']
                    }
                )
                
                # 2. Poblar DimCliente
                dim_cliente, _ = DimCliente.objects.get_or_create(
                    nombre_completo=row['cliente_nombre'],
                    defaults={
                        'comuna': row['comuna'],
                        'segmento': row['segmento']
                    }
                )
                
                # 3. Poblar DimTiempo
                fecha_val = row['fecha'].date() 
                dim_tiempo, _ = DimTiempo.objects.get_or_create(
                    fecha=fecha_val,
                    defaults={
                        'dia': fecha_val.day,
                        'mes': fecha_val.month,
                        'anio': fecha_val.year,
                        'trimestre': ((fecha_val.month - 1) // 3) + 1
                    }
                )
                
                # 4. Preparar la métrica calculada total_monto
                total_monto = row['precio_unitario'] * row['cantidad']
                
                # Instanciar el objeto FactVenta (pero NO guardarlo todavía)
                fact_venta = FactVenta(
                    producto=dim_producto,
                    cliente=dim_cliente,
                    tiempo=dim_tiempo,
                    cantidad=row['cantidad'],
                    precio_unitario=row['precio_unitario'],
                    total_monto=total_monto
                )
                
                fact_ventas_to_create.append(fact_venta)
                
            # Inserción masiva optimizada (bulk_create) para todos los hechos a la vez
            if fact_ventas_to_create:
                FactVenta.objects.bulk_create(fact_ventas_to_create)
                
            # Registrar cantidad de inserciones exitosas
            self.metrics['filas_exitosas'] = len(fact_ventas_to_create)
