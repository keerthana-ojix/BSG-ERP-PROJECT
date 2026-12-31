from django import forms
from django.contrib.auth import authenticate
from django.contrib.auth.forms import PasswordChangeForm

from apps.accounts.models import User, UserRole


class MobileLoginForm(forms.Form):
    mobile_number = forms.CharField(
        max_length=15,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Enter mobile number',
            'autocomplete': 'off',
            'autofocus': True,
        }),
    )
    password = forms.CharField(
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': 'Enter password',
            'autocomplete': 'new-password',
        }),
    )

    def clean(self):
        cleaned = super().clean()
        mobile = cleaned.get('mobile_number', '').strip()
        password = cleaned.get('password')
        if mobile and password:
            user_obj = User.objects.filter(mobile_number=mobile).first()
            if user_obj and not user_obj.is_active:
                raise forms.ValidationError('This account is inactive or pending approval.')
            user = authenticate(username=mobile, password=password)
            if not user:
                raise forms.ValidationError('Invalid mobile number or password.')
            cleaned['user'] = user
        return cleaned


class UserCreateForm(forms.ModelForm):
    password = forms.CharField(
        widget=forms.PasswordInput(attrs={'class': 'form-control'}),
        min_length=6,
    )

    class Meta:
        model = User
        fields = [
            'mobile_number', 'full_name', 'email', 'role',
            'district_association', 'local_association', 'school', 'is_active',
        ]
        widgets = {
            'mobile_number': forms.TextInput(attrs={'class': 'form-control'}),
            'full_name': forms.TextInput(attrs={'class': 'form-control'}),
            'email': forms.EmailInput(attrs={'class': 'form-control'}),
            'role': forms.Select(attrs={'class': 'form-select'}),
            'district_association': forms.Select(attrs={
                'class': 'form-select',
                'data-cascade-url': '/masters/ajax/local-associations/',
                'data-cascade-target': '#id_local_association',
                'data-cascade-param': 'district_association_id',
            }),
            'local_association': forms.Select(attrs={
                'class': 'form-select',
                'data-cascade-url': '/masters/ajax/schools/',
                'data-cascade-target': '#id_school',
                'data-cascade-param': 'local_association_id',
            }),
            'school': forms.Select(attrs={'class': 'form-select'}),
            'is_active': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }

    def clean(self):
        cleaned = super().clean()
        role = cleaned.get('role')
        if role == UserRole.DISTRICT_ASSOC and not cleaned.get('district_association'):
            self.add_error('district_association', 'District Association is required for this role.')
        if role == UserRole.LOCAL_ASSOC and not cleaned.get('local_association'):
            self.add_error('local_association', 'Local Association is required for this role.')
        if role == UserRole.SCHOOL and not cleaned.get('school'):
            self.add_error('school', 'School / College is required for this role.')
        return cleaned

    def save(self, commit=True):
        user = super().save(commit=False)
        user.set_password(self.cleaned_data['password'])
        if commit:
            user.save()
        return user


class UserUpdateForm(forms.ModelForm):
    new_password = forms.CharField(
        required=False,
        min_length=6,
        widget=forms.PasswordInput(attrs={'class': 'form-control', 'placeholder': 'Leave blank to keep unchanged'}),
    )

    class Meta:
        model = User
        fields = [
            'mobile_number', 'full_name', 'email', 'role',
            'district_association', 'local_association', 'school', 'is_active',
        ]
        widgets = {
            'mobile_number': forms.TextInput(attrs={'class': 'form-control'}),
            'full_name': forms.TextInput(attrs={'class': 'form-control'}),
            'email': forms.EmailInput(attrs={'class': 'form-control'}),
            'role': forms.Select(attrs={'class': 'form-select'}),
            'district_association': forms.Select(attrs={
                'class': 'form-select',
                'data-cascade-url': '/masters/ajax/local-associations/',
                'data-cascade-target': '#id_local_association',
                'data-cascade-param': 'district_association_id',
            }),
            'local_association': forms.Select(attrs={
                'class': 'form-select',
                'data-cascade-url': '/masters/ajax/schools/',
                'data-cascade-target': '#id_school',
                'data-cascade-param': 'local_association_id',
            }),
            'school': forms.Select(attrs={'class': 'form-select'}),
            'is_active': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }

    def save(self, commit=True):
        user = super().save(commit=False)
        pwd = self.cleaned_data.get('new_password')
        if pwd:
            user.set_password(pwd)
        if commit:
            user.save()
        return user


class ERPPasswordChangeForm(PasswordChangeForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs['class'] = 'form-control'
