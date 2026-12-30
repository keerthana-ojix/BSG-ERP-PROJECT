from django.contrib import admin
from apps.exams.models import (
    Achievement, Badge, Exam, ExamAnswer, ExamQuestion, ExamRequest, ExamResult,
    MemberAchievement, MemberBadge,
)

admin.site.register([
    Exam, ExamQuestion, ExamAnswer, Badge, Achievement,
    MemberAchievement, ExamRequest, ExamResult, MemberBadge,
])
