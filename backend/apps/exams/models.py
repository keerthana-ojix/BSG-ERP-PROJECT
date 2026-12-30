from django.conf import settings
from django.db import models
from django.utils import timezone

from apps.core.models import ApprovalStatus
from apps.masters.models import Group, Subject
from apps.membership.models import Member


class Exam(models.Model):
    name = models.CharField(max_length=180)
    subject = models.ForeignKey(Subject, on_delete=models.SET_NULL, null=True, blank=True, related_name='exams')
    group = models.ForeignKey(Group, on_delete=models.SET_NULL, null=True, blank=True, related_name='exams')
    max_marks = models.DecimalField(max_digits=6, decimal_places=2, default=100)
    pass_marks = models.DecimalField(max_digits=6, decimal_places=2, default=35)
    exam_date = models.DateField(null=True, blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = 'exams'
        ordering = ['name']

    def __str__(self):
        return self.name


class Badge(models.Model):
    name = models.CharField(max_length=150, unique=True)
    group = models.ForeignKey(Group, on_delete=models.SET_NULL, null=True, blank=True, related_name='badges')
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = 'badges'
        ordering = ['name']

    def __str__(self):
        return self.name


class Achievement(models.Model):
    name = models.CharField(max_length=180, unique=True)
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = 'achievements'
        ordering = ['name']

    def __str__(self):
        return self.name


class MemberAchievement(models.Model):
    member = models.ForeignKey(Member, on_delete=models.CASCADE, related_name='member_achievements')
    achievement = models.ForeignKey(Achievement, on_delete=models.PROTECT, related_name='member_achievements')
    remarks = models.TextField(blank=True)
    approval_status = models.CharField(
        max_length=32,
        choices=ApprovalStatus.choices,
        default=ApprovalStatus.PENDING_LOCAL,
        db_index=True,
    )
    is_active = models.BooleanField(default=False, db_index=True)
    submitted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='submitted_achievements'
    )
    submitted_at = models.DateTimeField(default=timezone.now)
    approved_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'member_achievements'
        ordering = ['-submitted_at']
        indexes = [models.Index(fields=['member', 'approval_status'])]

    def __str__(self):
        return f'{self.member.full_name} - {self.achievement.name}'


class ExamRequest(models.Model):
    exam = models.ForeignKey(Exam, on_delete=models.PROTECT, related_name='exam_requests')
    member = models.ForeignKey(Member, on_delete=models.CASCADE, related_name='exam_requests')
    linked_achievement = models.OneToOneField(
        MemberAchievement,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='exam_request',
    )
    remarks = models.TextField(blank=True)
    approval_status = models.CharField(
        max_length=32,
        choices=ApprovalStatus.choices,
        default=ApprovalStatus.PENDING_LOCAL,
        db_index=True,
    )
    submitted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='submitted_exam_requests'
    )
    submitted_at = models.DateTimeField(default=timezone.now)
    approved_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'exam_requests'
        ordering = ['-submitted_at']
        indexes = [models.Index(fields=['member', 'approval_status'])]

    def __str__(self):
        return f'{self.member.full_name} - {self.exam.name}'


class ResultStatus(models.TextChoices):
    PASS = 'pass', 'Pass'
    FAIL = 'fail', 'Fail'


class ExamResult(models.Model):
    exam_request = models.OneToOneField(ExamRequest, on_delete=models.CASCADE, related_name='result')
    marks_obtained = models.DecimalField(max_digits=6, decimal_places=2)
    grade = models.CharField(max_length=20, blank=True)
    result_status = models.CharField(max_length=10, choices=ResultStatus.choices, default=ResultStatus.PASS)
    remarks = models.TextField(blank=True)
    entered_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='entered_results'
    )
    entered_at = models.DateTimeField(default=timezone.now)

    class Meta:
        db_table = 'exam_results'
        ordering = ['-entered_at']

    def __str__(self):
        return f'{self.exam_request} - {self.marks_obtained} ({self.get_result_status_display()})'


class MemberBadge(models.Model):
    member = models.ForeignKey(Member, on_delete=models.CASCADE, related_name='member_badges')
    badge = models.ForeignKey(Badge, on_delete=models.PROTECT, related_name='member_badges')
    awarded_date = models.DateField(null=True, blank=True)
    remarks = models.TextField(blank=True)
    approval_status = models.CharField(
        max_length=32,
        choices=ApprovalStatus.choices,
        default=ApprovalStatus.PENDING_LOCAL,
        db_index=True,
    )
    is_active = models.BooleanField(default=False, db_index=True)
    submitted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='submitted_badges'
    )
    submitted_at = models.DateTimeField(default=timezone.now)
    approved_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'member_badges'
        ordering = ['-submitted_at']
        indexes = [models.Index(fields=['member', 'approval_status'])]

    def __str__(self):
        return f'{self.member.full_name} - {self.badge.name}'


class OptionChoice(models.TextChoices):
    A = 'A', 'Option A'
    B = 'B', 'Option B'
    C = 'C', 'Option C'
    D = 'D', 'Option D'


class ExamQuestion(models.Model):
    exam = models.ForeignKey(Exam, on_delete=models.CASCADE, related_name='questions')
    question_text = models.TextField()
    option_a = models.CharField(max_length=255)
    option_b = models.CharField(max_length=255)
    option_c = models.CharField(max_length=255)
    option_d = models.CharField(max_length=255)
    correct_option = models.CharField(max_length=1, choices=OptionChoice.choices, default=OptionChoice.A)
    marks = models.DecimalField(max_digits=5, decimal_places=2, default=1)
    order = models.PositiveIntegerField(default=0)

    class Meta:
        db_table = 'exam_questions'
        ordering = ['order', 'id']

    def __str__(self):
        return f'{self.exam.name}: {self.question_text[:50]}'


class ExamAnswer(models.Model):
    exam_request = models.ForeignKey(ExamRequest, on_delete=models.CASCADE, related_name='answers')
    question = models.ForeignKey(ExamQuestion, on_delete=models.CASCADE, related_name='answers')
    selected_option = models.CharField(max_length=1, choices=OptionChoice.choices)
    is_correct = models.BooleanField(default=False)
    marks_awarded = models.DecimalField(max_digits=5, decimal_places=2, default=0)

    class Meta:
        db_table = 'exam_answers'
        unique_together = ('exam_request', 'question')

    def __str__(self):
        return f'{self.exam_request} - Q#{self.question_id}: {self.selected_option}'
