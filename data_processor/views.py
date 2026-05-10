import os
import tempfile
from django.shortcuts import render, redirect
from django.contrib import messages
from django.db.models import Sum, Count
from django.db.models.functions import TruncMonth

from .models import FactVenta, DimProducto
from .services.etl_engine import ETLProcessor, ETLError


# ─────────────────────────────────────────────
#  1. VISTA: SUBIR ARCHIVO CSV
# ─────────────────────────────────────────────
def upload_view(request):
    """
    Recibe el archivo CSV via POST, valida su tipo y estructura,
    lo procesa con ETLProcessor y guarda las métricas en sesión.
    """
    if request.method == 'POST':
        # ── Validación técnica del archivo ──────────────────────────
        uploaded_file = request.FILES.get('file')

        if not uploaded_file:
            messages.error(request, 'No se recibió ningún archivo. Por favor, selecciona un archivo CSV.')
            return redirect('upload')

        if not uploaded_file.name.endswith('.csv'):
            messages.error(request, f'Extensión inválida: "{uploaded_file.name}". Solo se aceptan archivos .csv.')
            return redirect('upload')

        if uploaded_file.size == 0:
            messages.error(request, 'El archivo está vacío. Por favor, sube un archivo CSV con datos.')
            return redirect('upload')

        # ── Guardar el archivo temporalmente en disco ─────────────────
        # ETLProcessor recibe una ruta de archivo (compatibilidad con Pandas).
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

            # ── Guardar métricas en sesión para el Dashboard ──────────
            request.session['etl_metrics'] = metrics
            request.session['etl_filename'] = uploaded_file.name

            # ── Feedback de éxito y redirección ──────────────────────
            messages.success(
                request,
                f'✅ Archivo "{uploaded_file.name}" procesado correctamente. '
                f'{metrics["filas_exitosas"]} registros insertados en el Data Warehouse.'
            )
            return redirect('check_quality')

        except ETLError as e:
            # Errores estructurales: columnas faltantes, formato inválido
            messages.error(request, f'⛔ Error estructural en el CSV: {str(e)}')
            return redirect('upload')

        except Exception as e:
            # Errores inesperados: conexión a BD, permisos, etc.
            messages.error(request, f'⚠️ Error inesperado durante el procesamiento: {str(e)}')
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
    """
    metrics = request.session.get('etl_metrics', {
        'total_filas': 0,
        'filas_exitosas': 0,
        'filas_erroneas': 0,
        'filas_corregidas': 0,
        'tiempo_ejecucion': 0.0,
        'porcentaje_calidad': 0.0
    })
    return render(request, 'check_quality.html', {'metrics': metrics})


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
    metrics = request.session.get('etl_metrics', {
        'total_filas': 0,
        'filas_exitosas': 0,
        'filas_erroneas': 0,
        'filas_corregidas': 0,
        'tiempo_ejecucion': 0.0,
        'porcentaje_calidad': 0.0
    })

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
        'chart_categorias_data': chart_categorias_data,
        'chart_meses_labels': chart_meses_labels,
        'chart_meses_data': chart_meses_data,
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
