from django.urls import path
from apps.exams import views

app_name = 'exams'

urlpatterns = [
    path('masters/', views.exam_master_list, name='exam_master_list'),
    path('masters/<str:pk>/questions/', views.exam_questions, name='exam_questions'),
    path('questions/<str:pk>/delete/', views.exam_question_delete, name='exam_question_delete'),
    path('my-exams/', views.my_exams, name='my_exams'),
    path('take/<str:pk>/', views.take_online_exam, name='take_online_exam'),
    path('requests/', views.exam_request_list, name='exam_request_list'),
    path('requests/create/', views.exam_request_create, name='exam_request_create'),
    path('requests/<str:pk>/review/', views.exam_request_review, name='exam_request_review'),
    path('requests/<str:pk>/result/', views.exam_result_entry, name='exam_result_entry'),
    path('badges-achievements/', views.badge_assignment_list, name='badge_assignment_list'),
    path('badges/assign/', views.badge_assign, name='badge_assign'),
    path('badges/<str:pk>/review/', views.badge_review, name='badge_review'),
    path('achievements/assign/', views.achievement_assign, name='achievement_assign'),
    path('achievements/<str:pk>/review/', views.achievement_review, name='achievement_review'),
]
