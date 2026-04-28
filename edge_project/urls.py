from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from django.views.generic import RedirectView

urlpatterns = [
    path('', RedirectView.as_view(url='/vehicles/login/', permanent=False)),
    path('admin/', admin.site.urls),
    path('vehicles/', include('vehicles.urls', namespace='vehicles')),
    path('edge/', include('edge_computing.urls', namespace='edge')),
    path('blockchain/', include('blockchain_module.urls', namespace='blockchain')),
    path('tasks/', include('task_offloading.urls', namespace='tasks')),
    path('security/', include('security_module.urls', namespace='security')),
    path('admin-panel/', include('admin_panel.urls', namespace='admin_panel')),
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
