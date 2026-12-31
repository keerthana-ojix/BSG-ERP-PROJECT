from django.urls import path
from apps.events import views

app_name = 'events'

urlpatterns = [
    path('', views.event_list, name='event_list'),
    path('create/', views.event_create, name='event_create'),
    path('<str:pk>/edit/', views.event_edit, name='event_edit'),
    path('<str:pk>/delete/', views.event_delete, name='event_delete'),
    path('<str:pk>/attendance/', views.event_attendance, name='event_attendance'),
    path('census/', views.census_list, name='census_list'),
    path('census/create/', views.census_create, name='census_create'),
    path('certificates/', views.certificate_list, name='certificate_list'),
    path('certificates/upload/', views.certificate_create, name='certificate_create'),
]
