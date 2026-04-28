from django.urls import path
from . import views

app_name = 'vehicles'

urlpatterns = [
    path('register/', views.register_view, name='register'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('dashboard/', views.dashboard_view, name='dashboard'),
    path('submit-hazard/', views.submit_hazard_view, name='submit_hazard'),
    path('alerts/', views.view_alerts_view, name='alerts'),
    path('send-message/', views.send_message_view, name='send_message'),
    path('blockchain-history/', views.blockchain_history_view, name='blockchain_history'),
    path('my-hazards/', views.my_hazards_view, name='my_hazards'),
    path('api/send-data/', views.send_vehicle_data, name='api_send_data'),
]
