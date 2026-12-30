from django import forms

from apps.masters.forms import StyledModelForm
from apps.masters.models import School
from apps.membership.models import Member, PublicRegistration


class PublicRegistrationForm(StyledModelForm):
    password = forms.CharField(
        widget=forms.PasswordInput(attrs={'class': 'form-control', 'placeholder': 'Create a login password'}),
        min_length=6,
        help_text='Used to sign in after State approval activates your account.',
    )

    class Meta:
        model = PublicRegistration
        fields = [
            'school', 'group', 'full_name', 'mobile_number', 'email',
            'date_of_birth', 'gender', 'guardian_name', 'address', 'photo', 'id_document',
        ]
        widgets = {
            'date_of_birth': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'address': forms.Textarea(attrs={'rows': 2, 'class': 'form-control'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['school'].queryset = School.objects.filter(is_active=True)


class MemberEntryForm(StyledModelForm):
    class Meta:
        model = Member
        fields = [
            'school', 'group', 'member_code', 'full_name', 'mobile_number', 'email',
            'date_of_birth', 'gender', 'guardian_name', 'address', 'photo', 'id_document',
            'is_existing_member',
        ]
        widgets = {
            'date_of_birth': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'address': forms.Textarea(attrs={'rows': 2, 'class': 'form-control'}),
        }


class MemberEditForm(StyledModelForm):
    class Meta:
        model = Member
        fields = [
            'group', 'member_code', 'full_name', 'mobile_number', 'email',
            'date_of_birth', 'gender', 'guardian_name', 'address', 'photo', 'id_document',
        ]
        widgets = {
            'date_of_birth': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'address': forms.Textarea(attrs={'rows': 2, 'class': 'form-control'}),
        }
