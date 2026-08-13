"""
empmanagement URL Configuration
"""
from django.contrib import admin
from django.urls import path, include
from django.conf.urls.static import static
from django.conf import settings

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include('accounts.urls')),
    path('ems/', include('employee.urls')),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)

# Centralized Error Handlers
handler400 = 'employee.views.custom_400'
handler403 = 'employee.views.custom_403'
handler404 = 'employee.views.custom_404'
handler500 = 'employee.views.custom_500'
