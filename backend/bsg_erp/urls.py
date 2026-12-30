from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.shortcuts import redirect
from django.urls import include, path

urlpatterns = [
    path('django-admin/', admin.site.urls),
    path('', lambda request: redirect('accounts:dashboard_redirect' if request.user.is_authenticated else 'accounts:login')),
    path('accounts/', include('apps.accounts.urls')),
    path('masters/', include('apps.masters.urls')),
    path('membership/', include('apps.membership.urls')),
    path('exams/', include('apps.exams.urls')),
    path('events/', include('apps.events.urls')),
    path('communication/', include('apps.communication.urls')),
    path('reports/', include('apps.reports.urls')),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
