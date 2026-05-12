from django.db import models

# Dimensiones (Tablas maestras)
class DimProducto(models.Model):
    nombre = models.CharField(max_length=200)
    categoria = models.CharField(max_length=100, db_index=True)
    marca = models.CharField(max_length=100)
    precio_base = models.DecimalField(max_digits=10, decimal_places=2)

    def __str__(self):
        return self.nombre

class DimCliente(models.Model):
    nombre_completo = models.CharField(max_length=255)
    comuna = models.CharField(max_length=100)
    segmento = models.CharField(max_length=50)

    def __str__(self):
        return self.nombre_completo

class DimTiempo(models.Model):
    fecha = models.DateField(unique=True, db_index=True)
    dia = models.IntegerField()
    mes = models.IntegerField()
    anio = models.IntegerField()
    trimestre = models.IntegerField()

    def __str__(self):
        return str(self.fecha)

# Tabla de Hechos (Métricas y relaciones)
class FactVenta(models.Model):
    # Los índices (db_index=True) aceleran las consultas del Dashboard al permitir al
    # motor de base de datos (MySQL) localizar rápidamente los registros asociados a 
    # categorías específicas, fechas o claves foráneas sin necesidad de escanear la tabla completa.
    producto = models.ForeignKey(DimProducto, on_delete=models.CASCADE, db_index=True)
    cliente = models.ForeignKey(DimCliente, on_delete=models.CASCADE, db_index=True)
    tiempo = models.ForeignKey(DimTiempo, on_delete=models.CASCADE, db_index=True)
    
    cantidad = models.IntegerField()
    precio_unitario = models.DecimalField(max_digits=12, decimal_places=2)
    total_monto = models.DecimalField(max_digits=12, decimal_places=2)
    
    # Metadatos para auditoría ETL
    fecha_carga = models.DateTimeField(auto_now_add=True)