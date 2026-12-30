from django.urls import path
from apps.accounts import views

app_name = 'accounts'

urlpatterns = [
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('dashboard/', views.dashboard_redirect, name='dashboard_redirect'),
    path('dashboard/admin/', views.admin_dashboard, name='admin_dashboard'),
    path('dashboard/member/', views.member_dashboard, name='member_dashboard'),
    path('users/', views.user_list, name='user_list'),
    path('users/create/', views.user_create, name='user_create'),
    path('users/<str:pk>/edit/', views.user_edit, name='user_edit'),
    path('users/<str:pk>/toggle-active/', views.user_toggle_active, name='user_toggle_active'),
    path('password/change/', views.password_change_view, name='password_change'),
]
