from django.urls import path
from apps.reports import views

app_name = 'reports'

urlpatterns = [
    path('', views.report_hub, name='report_hub'),
    path('export/', views.export_report_excel, name='export_report_excel'),
    path('import/', views.excel_import, name='excel_import'),
    path('import/sample/<str:import_type>/', views.excel_sample_template, name='excel_sample_template'),
    path('member/<str:pk>/print/', views.print_member_details, name='print_member_details'),
    path('member/<str:pk>/progress-card/', views.progress_card_view, name='progress_card_view'),
    path('member/<str:pk>/pdf/', views.member_progress_card_pdf, name='member_progress_card_pdf'),
    path('my-progress-card/view/', views.my_progress_card_view, name='my_progress_card_view'),
    path('my-progress-card/', views.my_progress_card_pdf, name='my_progress_card_pdf'),
]
