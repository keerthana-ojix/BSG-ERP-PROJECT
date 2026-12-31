from django.urls import path
from apps.masters import views

app_name = 'masters'

urlpatterns = [
    path('geography/', views.state_list, name='state_list'),
    path('geography/district/<str:pk>/delete/', views.district_delete, name='district_delete'),
    path('lookups/', views.lookup_masters, name='lookup_masters'),
    path('district-associations/', views.district_assoc_list, name='district_assoc_list'),
    path('district-associations/create/', views.district_assoc_create, name='district_assoc_create'),
    path('district-associations/<str:pk>/delete/', views.district_assoc_delete, name='district_assoc_delete'),
    path('local-associations/', views.local_assoc_list, name='local_assoc_list'),
    path('local-associations/create/', views.local_assoc_create, name='local_assoc_create'),
    path('local-associations/<str:pk>/edit/', views.local_assoc_edit, name='local_assoc_edit'),
    path('local-associations/<str:pk>/delete/', views.local_assoc_delete, name='local_assoc_delete'),
    path('local-associations/<str:pk>/review/', views.local_assoc_review, name='local_assoc_review'),
    path('schools/', views.school_list, name='school_list'),
    path('schools/create/', views.school_create, name='school_create'),
    path('schools/<str:pk>/edit/', views.school_edit, name='school_edit'),
    path('schools/<str:pk>/delete/', views.school_delete, name='school_delete'),
    path('schools/<str:pk>/review/', views.school_review, name='school_review'),
    path('unit-leaders/', views.unit_leader_list, name='unit_leader_list'),
    path('unit-leaders/create/', views.unit_leader_create, name='unit_leader_create'),
    path('unit-leaders/<str:pk>/edit/', views.unit_leader_edit, name='unit_leader_edit'),
    path('unit-leaders/<str:pk>/delete/', views.unit_leader_delete, name='unit_leader_delete'),
    path('ajax/districts/', views.ajax_districts, name='ajax_districts'),
    path('ajax/cities/', views.ajax_cities, name='ajax_cities'),
    path('ajax/district-associations/', views.ajax_district_assocs, name='ajax_district_assocs'),
    path('ajax/local-associations/', views.ajax_local_assocs, name='ajax_local_assocs'),
    path('ajax/schools/', views.ajax_schools, name='ajax_schools'),
    path('ajax/unit-leaders/', views.ajax_unit_leaders, name='ajax_unit_leaders'),
    path('ajax/members/', views.ajax_members, name='ajax_members'),
]
