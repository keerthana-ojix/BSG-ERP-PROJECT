from django.urls import path
from apps.membership import views

app_name = 'membership'

urlpatterns = [
    path('public-register/', views.public_register, name='public_register'),
    path('public-registrations/', views.public_registration_queue, name='public_registration_queue'),
    path('public-registrations/<str:pk>/review/', views.public_registration_review, name='public_registration_review'),
    path('student-entry/', views.student_entry, name='student_entry'),
    path('members/', views.member_list, name='member_list'),
    path('members/<str:pk>/', views.member_detail, name='member_detail'),
    path('members/<str:pk>/edit/', views.member_edit, name='member_edit'),
    path('my-profile/', views.member_my_profile, name='member_my_profile'),
    path('approvals/', views.member_approval_queue, name='member_approval_queue'),
    path('approvals/<str:pk>/review/', views.member_review, name='member_review'),
]
