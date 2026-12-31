from django.urls import path
from apps.communication import views

app_name = 'communication'

urlpatterns = [
    path('circulars/', views.circular_list, name='circular_list'),
    path('circulars/<str:pk>/delete/', views.circular_delete, name='circular_delete'),
    path('gallery/', views.gallery_list, name='gallery_list'),
    path('publications/', views.publication_list, name='publication_list'),
    path('committees/', views.committee_list, name='committee_list'),
    path('tickets/', views.ticket_list, name='ticket_list'),
    path('tickets/create/', views.ticket_create, name='ticket_create'),
    path('tickets/<str:pk>/', views.ticket_detail, name='ticket_detail'),
    path('tickets/<str:pk>/close/', views.ticket_close, name='ticket_close'),
    path('tickets/<str:pk>/reopen/', views.ticket_reopen, name='ticket_reopen'),
]
