from django.urls import path
from . import views

app_name = 'tasks'

urlpatterns = [
    path('', views.task_list_view, name='list'),
    path('submit/', views.submit_task_view, name='submit'),
    path('<str:task_id>/', views.task_detail_view, name='detail'),
]
