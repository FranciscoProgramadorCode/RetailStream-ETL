import os
import logging
import tempfile

from django.shortcuts import render, redirect
from django.contrib import messages
from django.db.models import Sum, Count
from django.db.models.functions import TruncMonth

from .models import FactVenta, DimProducto
from .services.etl_engine import ETLProcessor, ETLError

logger = logging.getLogger(__name__)


# ─────────────────────────────────────────────
#  1. VISTA: SUBIR ARCHIVO CSV
# ─────────────────────────────────────────────
def upload_view(request):
    """
    Recibe el archivo CSV via POST, valida su tipo y estructura,
    lo procesa con ETLProcessor y guarda las métricas en sesión.

    Flujo:
        1. Validación técnica del archivo (presencia, extensión, tamaño).
        2. Escritura en archivo temporal para compatibilidad con Pandas.
        3. Ejecución del Motor ETL (Extract → Transform → Load).
        4. Almacenamiento de métricas en request.session['etl_metrics'].
        5. Feedback visual con messages.success / messages.error.
    """
    if request.method == 'POST':

        # ── Validación técnica del archivo ──────────────────────────
        uploaded_file = request.FILES.get('file')

        if not uploaded_file:
            messages.error(request, '⛔ No se recibió ningún archivo. Por favor, selecciona un CSV.')
            return redirect('upload')

        if not uploaded_file.name.lower().endswith('.csv'):
            messages.error(
                request,
                f'⛔ Extensión inválida: "{uploaded_file.name}". Solo se aceptan archivos .csv.'
            )
            return redirect('upload')

        if uploaded_file.size == 0:
            messages.error(request, '⛔ El archivo está vacío. Sube un CSV con datos reales.')
            return redirect('upload')

        # Validación "Pre-vuelo": Límite de tamaño (ej. 10MB)
        if uploaded_file.size > 10 * 1024 * 1024:
            messages.error(request, '⛔ El archivo es demasiado grande (límite: 10MB).')
            return redirect('upload')

        # Validación "Pre-vuelo": Verificar si hay registros (más de 1 línea, considerando header)
        try:
            first_bytes = uploaded_file.read(2048).decode('utf-8')
            if len(first_bytes.splitlines()) < 2:
                messages.error(request, '⛔ El archivo no contiene registros (solo encabezados o vacío).')
                return redirect('upload')
        except Exception:
            pass # Si falla por codificación, el ETL lo atrapará luego
        finally:
            uploaded_file.seek(0) # Reiniciar el cursor para el procesamiento posterior

        # ── Guardar el archivo temporalmente en disco ─────────────────
        # ETLProcessor recibe una ruta de archivo para Pandas (pd.read_csv).
        tmp_file = None
        try:
            suffix = os.path.splitext(uploaded_file.name)[1]
            with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
                for chunk in uploaded_file.chunks():
                    tmp.write(chunk)
                tmp_file = tmp.name

            # ── Instanciar y ejecutar el Motor ETL ───────────────────
            processor = ETLProcessor(file_path=tmp_file)
            metrics = processor.process()  # Extract → Transform → Load

            # ── Captura de KPIs: Guardar métricas en sesión ───────────
            # El dashboard y la vista de calidad consumen estos datos.
            request.session['etl_metrics'] = metrics
            request.session['etl_filename'] = uploaded_file.name
            # Forzar persistencia explícita de la sesión
            request.session.modified = True

            # ── Feedback visual de éxito ──────────────────────────────
            calidad = metrics.get('porcentaje_calidad', 0.0)
            exitosas = metrics.get('filas_exitosas', 0)
            erroneas = metrics.get('filas_erroneas', 0)
            tiempo   = metrics.get('tiempo_ejecucion', 0.0)

            messages.success(
                request,
                f'✅ Proceso completado: {calidad:.1f}% de calidad — '
                f'{exitosas} registros insertados, {erroneas} descartados '
                f'({tiempo}s de ejecución).'
            )
            logger.info(
                "ETL completado: archivo=%s | calidad=%.2f%% | exitosas=%d | erroneas=%d",
                uploaded_file.name, calidad, exitosas, erroneas,
            )
            return redirect('check_quality')

        except ETLError as exc:
            # Errores estructurales: columnas faltantes, archivo ilegible, etc.
            logger.warning("ETLError para archivo '%s': %s", uploaded_file.name, exc)
            messages.error(request, f'⛔ Error estructural en el CSV: {exc}')
            return redirect('upload')

        except Exception as exc:
            # Errores catastróficos: BD caída, permisos, etc.
            logger.exception("Error inesperado durante el procesamiento ETL: %s", exc)
            messages.error(
                request,
                f'⚠️ Error inesperado durante el procesamiento. '
                f'Detalle técnico: {exc}'
            )
            return redirect('upload')

        finally:
            # Limpiar siempre el archivo temporal del disco
            if tmp_file and os.path.exists(tmp_file):
                os.remove(tmp_file)

    # Petición GET: renderizar formulario de carga
    return render(request, 'upload.html')


# ─────────────────────────────────────────────
#  2. VISTA: MESA DE CALIDAD
# ─────────────────────────────────────────────
def check_quality_view(request):
    """
    Muestra el perfil de calidad del último proceso ETL,
    recuperando las métricas guardadas en la sesión.
    Incluye ahora el desglose granular de errores (nulos, negativas, duplicados).
    """
    default_metrics = {
        'total_filas': 0,
        'filas_exitosas': 0,
        'filas_erroneas': 0,
        'filas_corregidas': 0,
        'filas_duplicadas': 0,
        'filas_descartadas_nulos': 0,
        'filas_descartadas_negativas': 0,
        'tiempo_ejecucion': 0.0,
        'porcentaje_calidad': 0.0,
    }
    metrics = request.session.get('etl_metrics', default_metrics)
    etl_filename = request.session.get('etl_filename', '—')

    context = {
        'metrics': metrics,
        'etl_filename': etl_filename,
    }
    return render(request, 'check_quality.html', context)


# ─────────────────────────────────────────────
#  3. VISTA: DASHBOARD ANALÍTICO
# ─────────────────────────────────────────────
def dashboard_view(request):
    """
    Dashboard principal. Recupera métricas de sesión y realiza
    consultas optimizadas a FactVenta para los gráficos de Chart.js.
    Separación de responsabilidades: cero lógica ETL aquí.
    """
    # ── Métricas del último proceso ETL (desde sesión) ──────────────
    default_metrics = {
        'total_filas': 0,
        'filas_exitosas': 0,
        'filas_erroneas': 0,
        'filas_corregidas': 0,
        'filas_duplicadas': 0,
        'filas_descartadas_nulos': 0,
        'filas_descartadas_negativas': 0,
        'tiempo_ejecucion': 0.0,
        'porcentaje_calidad': 0.0,
    }
    metrics = request.session.get('etl_metrics', default_metrics)

    # ── Preview de los últimos 10 registros del Warehouse ───────────
    facts_sample = FactVenta.objects.select_related(
        'producto', 'cliente', 'tiempo'
    ).order_by('-id')[:10]

    # ── Datos para gráfico: Ventas por Categoría (Barras) ───────────
    ventas_por_categoria = (
        FactVenta.objects
        .values('producto__categoria')
        .annotate(total=Sum('total_monto'))
        .order_by('-total')[:8]
    )
    chart_categorias_labels = [v['producto__categoria'] for v in ventas_por_categoria]
    chart_categorias_data   = [float(v['total']) for v in ventas_por_categoria]

    # ── Datos para gráfico: Ventas por Mes (Línea de tiempo) ────────
    ventas_por_mes = (
        FactVenta.objects
        .annotate(mes=TruncMonth('tiempo__fecha'))
        .values('mes')
        .annotate(total=Sum('total_monto'), registros=Count('id'))
        .order_by('mes')[:12]
    )
    chart_meses_labels = [
        v['mes'].strftime('%b %Y') if v['mes'] else '' for v in ventas_por_mes
    ]
    chart_meses_data = [float(v['total']) for v in ventas_por_mes]

    context = {
        'metrics': metrics,
        'facts_sample': facts_sample,
        'etl_filename': request.session.get('etl_filename', '—'),
        # Gráficos — se serializa como JSON-safe en el template
        'chart_categorias_labels': chart_categorias_labels,
        'chart_categorias_data':   chart_categorias_data,
        'chart_meses_labels':      chart_meses_labels,
        'chart_meses_data':        chart_meses_data,
    }
    return render(request, 'dashboard.html', context)


# ─────────────────────────────────────────────
#  4. VISTA: WAREHOUSE (tabla completa)
# ─────────────────────────────────────────────
def warehouse_view(request):
    """Vista de tabla completa del Data Warehouse (FactVenta)."""
    facts = FactVenta.objects.select_related(
        'producto', 'cliente', 'tiempo'
    ).order_by('-id')

    context = {'facts': facts}
    return render(request, 'warehouse.html', context)
