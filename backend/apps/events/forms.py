from django import forms

from apps.events.models import CensusRecord, Certificate, Event, EventAttendance
from apps.masters.forms import StyledModelForm
from apps.membership.models import Member


class EventForm(StyledModelForm):
    class Meta:
        model = Event
        fields = ['title', 'description', 'event_date', 'end_date', 'venue', 'district_association', 'local_association', 'school', 'is_active']
        widgets = {
            'event_date': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'end_date': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'description': forms.Textarea(attrs={'rows': 2, 'class': 'form-control'}),
        }


class EventAttendanceForm(StyledModelForm):
    class Meta:
        model = EventAttendance
        fields = ['member', 'status', 'remarks']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['member'].queryset = Member.objects.filter(is_active=True)


class CensusRecordForm(StyledModelForm):
    class Meta:
        model = CensusRecord
        fields = ['school', 'census_year', 'group', 'total_boys', 'total_girls', 'total_unit_leaders', 'remarks']
        widgets = {'remarks': forms.Textarea(attrs={'rows': 2, 'class': 'form-control'})}


class CertificateForm(StyledModelForm):
    class Meta:
        model = Certificate
        fields = ['member', 'title', 'certificate_number', 'issued_date', 'certificate_file', 'remarks']
        widgets = {
            'issued_date': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'remarks': forms.Textarea(attrs={'rows': 2, 'class': 'form-control'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['member'].queryset = Member.objects.filter(is_active=True)
