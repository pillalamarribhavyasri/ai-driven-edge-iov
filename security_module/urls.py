from django.urls import path
from . import views

app_name = 'security'

urlpatterns = [
    path('', views.security_dashboard_view, name='dashboard'),
    path('encrypt/', views.encrypt_data_view, name='encrypt'),
    path('zkp/', views.zkp_verify_view, name='zkp'),
    path('access-control/', views.access_control_view, name='access_control'),
]
