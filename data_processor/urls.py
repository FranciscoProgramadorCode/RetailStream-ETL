from django.urls import path
from . import views

urlpatterns = [
    path('', views.dashboard_view, name='dashboard'),
    path('upload/', views.upload_view, name='upload'),
    path('quality/', views.check_quality_view, name='check_quality'),
    path('warehouse/', views.warehouse_view, name='warehouse'),
]
