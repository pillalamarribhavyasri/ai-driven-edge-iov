from django.urls import path
from . import views

app_name = 'edge'

urlpatterns = [
    path('', views.edge_dashboard_view, name='dashboard'),
    path('run-ddqn/', views.run_ddqn_view, name='run_ddqn'),
    path('metrics/', views.system_metrics_view, name='metrics'),
    path('api/performance/', views.api_performance_view, name='api_performance'),
]
