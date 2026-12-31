from django.conf import settings
from django.contrib import admin
from django.shortcuts import redirect
from django.urls import include, path, re_path

from apps.core.storage import serve_media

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
    re_path(r'^media/(?P<path>.*)$', serve_media, name='serve_media'),
]
