from django.urls import path
from . import views

app_name = 'admin_panel'

urlpatterns = [
    path('', views.admin_dashboard_view, name='dashboard'),
    path('users/', views.user_list_view, name='user_list'),
    path('hazards/', views.hazard_list_view, name='hazard_list'),
    path('hazards/<int:hazard_id>/action/', views.approve_hazard_view, name='approve_hazard'),
    path('blockchain/', views.blockchain_view, name='blockchain'),
    path('performance/', views.performance_view, name='performance'),
    path('nodes/', views.node_management_view, name='nodes'),
    path('audit/', views.audit_log_view, name='audit_log'),
    path('broadcast/', views.broadcast_view, name='broadcast'),
    path('api/simulation-data/', views.get_simulation_data, name='simulation_data'),
    path('api/toggle-simulation/', views.toggle_simulation, name='toggle_simulation'),
]
