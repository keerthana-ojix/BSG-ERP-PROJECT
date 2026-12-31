from django import forms

from apps.masters.models import (
    City, Designation, District, DistrictAssociation, EducationType,
    Group, LocalAssociation, School, State, Subject, UnitLeader,
)


def _style_fields(form):
    for field in form.fields.values():
        widget = field.widget
        if isinstance(widget, forms.CheckboxInput):
            widget.attrs.setdefault('class', 'form-check-input')
        elif isinstance(widget, forms.Select):
            widget.attrs.setdefault('class', 'form-select')
        else:
            widget.attrs.setdefault('class', 'form-control')


class StyledModelForm(forms.ModelForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        _style_fields(self)


class StateForm(StyledModelForm):
    class Meta:
        model = State
        fields = ['name', 'code', 'is_active']


KARNATAKA_DISTRICT_CODES = {
    'Bagalkot': 'KA-BGK-DA',
    'Ballari': 'KA-BLY-DA',
    'Belagavi': 'KA-BGM-DA',
    'Bengaluru Rural': 'KA-BLR-R-DA',
    'Bengaluru Urban': 'KA-BLR-U-DA',
    'Bidar': 'KA-BDR-DA',
    'Chamarajanagar': 'KA-CMN-DA',
    'Chikkaballapur': 'KA-CBP-DA',
    'Chikkamagaluru': 'KA-CKM-DA',
    'Chitradurga': 'KA-CTA-DA',
    'Dakshina Kannada': 'KA-DK-DA',
    'Davanagere': 'KA-DVG-DA',
    'Dharwad': 'KA-DWD-DA',
    'Gadag': 'KA-GDG-DA',
    'Hassan': 'KA-HSN-DA',
    'Haveri': 'KA-HVR-DA',
    'Kalaburagi': 'KA-KLB-DA',
    'Kodagu': 'KA-KDG-DA',
    'Kolar': 'KA-KLR-DA',
    'Koppal': 'KA-KPL-DA',
    'Mandya': 'KA-MND-DA',
    'Mysuru': 'KA-MYS-DA',
    'Raichur': 'KA-RCR-DA',
    'Ramanagara': 'KA-RMN-DA',
    'Shivamogga': 'KA-SMG-DA',
    'Tumakuru': 'KA-TMK-DA',
    'Udupi': 'KA-UDP-DA',
    'Uttara Kannada': 'KA-UK-DA',
    'Vijayanagara': 'KA-VJN-DA',
    'Vijayapura': 'KA-VJP-DA',
    'Yadgir': 'KA-YDG-DA',
}

KARNATAKA_DISTRICT_CHOICES = [
    ('', '-- Select Karnataka District --'),
    ('Bagalkot', 'Bagalkot'),
    ('Ballari', 'Ballari'),
    ('Belagavi', 'Belagavi'),
    ('Bengaluru Rural', 'Bengaluru Rural'),
    ('Bengaluru Urban', 'Bengaluru Urban'),
    ('Bidar', 'Bidar'),
    ('Chamarajanagar', 'Chamarajanagar'),
    ('Chikkaballapur', 'Chikkaballapur'),
    ('Chikkamagaluru', 'Chikkamagaluru'),
    ('Chitradurga', 'Chitradurga'),
    ('Dakshina Kannada', 'Dakshina Kannada'),
    ('Davanagere', 'Davanagere'),
    ('Dharwad', 'Dharwad'),
    ('Gadag', 'Gadag'),
    ('Hassan', 'Hassan'),
    ('Haveri', 'Haveri'),
    ('Kalaburagi', 'Kalaburagi'),
    ('Kodagu', 'Kodagu'),
    ('Kolar', 'Kolar'),
    ('Koppal', 'Koppal'),
    ('Mandya', 'Mandya'),
    ('Mysuru', 'Mysuru'),
    ('Raichur', 'Raichur'),
    ('Ramanagara', 'Ramanagara'),
    ('Shivamogga', 'Shivamogga'),
    ('Tumakuru', 'Tumakuru'),
    ('Udupi', 'Udupi'),
    ('Uttara Kannada', 'Uttara Kannada'),
    ('Vijayanagara', 'Vijayanagara'),
    ('Vijayapura', 'Vijayapura'),
    ('Yadgir', 'Yadgir'),
]

SAMPLE_SCHOOL_NAMES = [
    'Govt High School Malleswaram',
    'National Public School Indiranagar',
    'St Josephs Boys High School',
    'Kendriya Vidyalaya Hebbal',
    'Maharaja PU College Mysuru',
    'St Philomenas High School Mysuru',
    'Govt Girls High School Mysuru',
    'St Aloysius High School Mangaluru',
    'Canara High School Urwa',
    'Basel Mission High School Dharwad',
    'KLE Society High School Hubballi',
    'St Pauls High School Belagavi',
    'Govt High School Belagavi',
    'Siddaganga High School Tumakuru',
    'National High School Shivamogga',
    'Bapuji High School Davanagere',
    'Sharanabasaveshwara Public School Kalaburagi',
    'MGM PU College Udupi',
    'Malnad High School Hassan',
    'PES Public School Mandya',
]


class DistrictForm(StyledModelForm):
    name = forms.ChoiceField(
        choices=KARNATAKA_DISTRICT_CHOICES,
        widget=forms.Select(attrs={'class': 'form-select'}),
        label='District Name',
    )

    class Meta:
        model = District
        fields = ['state', 'name', 'is_active']


class CityForm(StyledModelForm):
    class Meta:
        model = City
        fields = ['district', 'name', 'is_active']


class DistrictAssociationForm(StyledModelForm):
    class Meta:
        model = DistrictAssociation
        fields = ['district', 'name', 'code', 'contact_person', 'phone', 'email', 'address', 'is_active']


class LocalAssociationForm(StyledModelForm):
    class Meta:
        model = LocalAssociation
        fields = ['district_association', 'name', 'code', 'contact_person', 'phone', 'email', 'address']


class EducationTypeForm(StyledModelForm):
    class Meta:
        model = EducationType
        fields = ['name', 'is_active']


class DesignationForm(StyledModelForm):
    class Meta:
        model = Designation
        fields = ['name', 'is_active']


class GroupForm(StyledModelForm):
    class Meta:
        model = Group
        fields = ['name', 'description', 'is_active']


class SubjectForm(StyledModelForm):
    class Meta:
        model = Subject
        fields = ['name', 'code', 'is_active']


class SchoolForm(StyledModelForm):
    class Meta:
        model = School
        fields = [
            'local_association', 'district_association', 'city', 'education_type',
            'name', 'code', 'principal_name', 'phone', 'email', 'address',
        ]
        widgets = {
            'name': forms.TextInput(attrs={
                'class': 'form-control',
                'list': 'karnataka-schools-list',
                'placeholder': 'Select or type school name...',
            }),
            'district_association': forms.Select(attrs={
                'class': 'form-select',
                'data-cascade-url': '/masters/ajax/local-associations/',
                'data-cascade-target': '#id_local_association',
                'data-cascade-param': 'district_association_id',
            }),
        }


class UnitLeaderForm(StyledModelForm):
    class Meta:
        model = UnitLeader
        fields = ['school', 'designation', 'full_name', 'mobile_number', 'email', 'training_document', 'is_active']


class ApprovalRemarksForm(forms.Form):
    action = forms.ChoiceField(choices=[('approve', 'Approve'), ('reject', 'Reject')])
    remarks = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={'class': 'form-control', 'rows': 2, 'placeholder': 'Comments / rejection reason...'}),
    )

    def clean(self):
        cleaned = super().clean()
        if cleaned.get('action') == 'reject' and not cleaned.get('remarks', '').strip():
            self.add_error('remarks', 'Rejection reason is required when rejecting a record.')
        return cleaned
