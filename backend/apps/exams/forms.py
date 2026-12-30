from django import forms

from apps.exams.models import (
    Achievement, Badge, Exam, ExamQuestion, ExamRequest, ExamResult, MemberAchievement, MemberBadge,
)
from apps.masters.forms import StyledModelForm
from apps.membership.models import Member


class ExamForm(StyledModelForm):
    class Meta:
        model = Exam
        fields = ['name', 'subject', 'group', 'max_marks', 'pass_marks', 'exam_date', 'is_active']
        widgets = {'exam_date': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'})}


class BadgeForm(StyledModelForm):
    class Meta:
        model = Badge
        fields = ['name', 'group', 'description', 'is_active']
        widgets = {'description': forms.Textarea(attrs={'rows': 2, 'class': 'form-control'})}


class AchievementForm(StyledModelForm):
    class Meta:
        model = Achievement
        fields = ['name', 'description', 'is_active']
        widgets = {'description': forms.Textarea(attrs={'rows': 2, 'class': 'form-control'})}


class ExamRequestForm(StyledModelForm):
    achievement = forms.ModelChoiceField(
        queryset=Achievement.objects.filter(is_active=True),
        required=False,
        help_text='Optional: links a member achievement that activates upon final exam approval.',
    )

    class Meta:
        model = ExamRequest
        fields = ['exam', 'member', 'remarks']
        widgets = {'remarks': forms.Textarea(attrs={'rows': 2, 'class': 'form-control'})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['achievement'].widget.attrs['class'] = 'form-select'
        self.fields['member'].queryset = Member.objects.filter(is_active=True)


class ExamResultForm(StyledModelForm):
    class Meta:
        model = ExamResult
        fields = ['marks_obtained', 'grade', 'result_status', 'remarks']
        widgets = {'remarks': forms.Textarea(attrs={'rows': 2, 'class': 'form-control'})}


class MemberBadgeForm(StyledModelForm):
    class Meta:
        model = MemberBadge
        fields = ['member', 'badge', 'awarded_date', 'remarks']
        widgets = {
            'awarded_date': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'remarks': forms.Textarea(attrs={'rows': 2, 'class': 'form-control'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['member'].queryset = Member.objects.filter(is_active=True)


class ExamQuestionForm(StyledModelForm):
    class Meta:
        model = ExamQuestion
        fields = [
            'question_text', 'option_a', 'option_b', 'option_c', 'option_d',
            'correct_option', 'marks', 'order',
        ]
        widgets = {'question_text': forms.Textarea(attrs={'rows': 2, 'class': 'form-control'})}


class MemberAchievementForm(StyledModelForm):
    class Meta:
        model = MemberAchievement
        fields = ['member', 'achievement', 'remarks']
        widgets = {'remarks': forms.Textarea(attrs={'rows': 2, 'class': 'form-control'})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['member'].queryset = Member.objects.filter(is_active=True)


class ExamQuestionForm(StyledModelForm):
    class Meta:
        model = ExamQuestion
        fields = [
            'question_text', 'option_a', 'option_b', 'option_c', 'option_d',
            'correct_option', 'marks', 'order',
        ]
        widgets = {'question_text': forms.Textarea(attrs={'rows': 2, 'class': 'form-control'})}
