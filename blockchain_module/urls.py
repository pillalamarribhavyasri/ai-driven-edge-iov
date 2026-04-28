from django.urls import path
from . import views

app_name = 'blockchain'

urlpatterns = [
    path('', views.blockchain_dashboard_view, name='dashboard'),
    path('block/<int:block_index>/', views.block_detail_view, name='block_detail'),
    path('verify/', views.verify_view, name='verify'),
    path('pbft-log/', views.pbft_log_view, name='pbft_log'),
    path('api/stats/', views.api_blockchain_stats, name='api_stats'),
]
