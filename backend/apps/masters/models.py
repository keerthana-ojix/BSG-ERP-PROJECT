from django.conf import settings
from django.db import models
from django.utils import timezone

from apps.core.models import ApprovalStatus, validate_document_file


class State(models.Model):
    name = models.CharField(max_length=120, unique=True)
    code = models.CharField(max_length=10, blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = 'states'
        ordering = ['name']

    def __str__(self):
        return self.name


class District(models.Model):
    state = models.ForeignKey(State, on_delete=models.CASCADE, related_name='districts')
    name = models.CharField(max_length=120)
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = 'districts'
        unique_together = ('state', 'name')
        ordering = ['name']

    def __str__(self):
        return f'{self.name} ({self.state.name})'


class City(models.Model):
    district = models.ForeignKey(District, on_delete=models.CASCADE, related_name='cities')
    name = models.CharField(max_length=120)
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = 'cities'
        unique_together = ('district', 'name')
        verbose_name_plural = 'Cities'
        ordering = ['name']

    def __str__(self):
        return self.name


class DistrictAssociation(models.Model):
    district = models.ForeignKey(District, on_delete=models.PROTECT, related_name='district_associations')
    name = models.CharField(max_length=180)
    code = models.CharField(max_length=40, blank=True)
    contact_person = models.CharField(max_length=150, blank=True)
    phone = models.CharField(max_length=20, blank=True)
    email = models.EmailField(blank=True)
    address = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        db_table = 'district_associations'
        ordering = ['name']
        indexes = [models.Index(fields=['district', 'is_active'])]

    def __str__(self):
        return self.name


class LocalAssociation(models.Model):
    district_association = models.ForeignKey(
        DistrictAssociation, on_delete=models.PROTECT, related_name='local_associations'
    )
    name = models.CharField(max_length=180)
    code = models.CharField(max_length=40, blank=True)
    contact_person = models.CharField(max_length=150, blank=True)
    phone = models.CharField(max_length=20, blank=True)
    email = models.EmailField(blank=True)
    address = models.TextField(blank=True)

    approval_status = models.CharField(
        max_length=32,
        choices=ApprovalStatus.choices,
        default=ApprovalStatus.PENDING_STATE,
        db_index=True,
    )
    is_active = models.BooleanField(default=False, db_index=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='created_local_assocs'
    )
    submitted_at = models.DateTimeField(default=timezone.now)
    approved_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'local_associations'
        ordering = ['name']
        indexes = [models.Index(fields=['district_association', 'approval_status'])]

    def __str__(self):
        return f'{self.name} ({self.district_association.name})'


class EducationType(models.Model):
    name = models.CharField(max_length=120, unique=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = 'education_types'
        ordering = ['name']

    def __str__(self):
        return self.name


class Designation(models.Model):
    name = models.CharField(max_length=120, unique=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = 'designations'
        ordering = ['name']

    def __str__(self):
        return self.name


class Group(models.Model):
    name = models.CharField(max_length=120, unique=True)
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = 'groups'
        ordering = ['name']

    def __str__(self):
        return self.name


class Subject(models.Model):
    name = models.CharField(max_length=150, unique=True)
    code = models.CharField(max_length=30, blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = 'subjects'
        ordering = ['name']

    def __str__(self):
        return self.name


class School(models.Model):
    local_association = models.ForeignKey(
        LocalAssociation, on_delete=models.PROTECT, related_name='schools'
    )
    district_association = models.ForeignKey(
        DistrictAssociation, on_delete=models.PROTECT, related_name='schools'
    )
    city = models.ForeignKey(City, on_delete=models.PROTECT, related_name='schools', null=True, blank=True)
    education_type = models.ForeignKey(
        EducationType, on_delete=models.PROTECT, related_name='schools', null=True, blank=True
    )
    name = models.CharField(max_length=220)
    code = models.CharField(max_length=50, blank=True)
    principal_name = models.CharField(max_length=150, blank=True)
    phone = models.CharField(max_length=20, blank=True)
    email = models.EmailField(blank=True)
    address = models.TextField(blank=True)

    approval_status = models.CharField(
        max_length=32,
        choices=ApprovalStatus.choices,
        default=ApprovalStatus.PENDING_DISTRICT,
        db_index=True,
    )
    is_active = models.BooleanField(default=False, db_index=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='created_schools'
    )
    submitted_at = models.DateTimeField(default=timezone.now)
    approved_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'schools'
        ordering = ['name']
        indexes = [
            models.Index(fields=['local_association', 'approval_status']),
            models.Index(fields=['district_association', 'approval_status']),
        ]

    def __str__(self):
        return self.name


class UnitLeader(models.Model):
    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name='unit_leaders')
    designation = models.ForeignKey(Designation, on_delete=models.PROTECT, related_name='unit_leaders')
    full_name = models.CharField(max_length=150)
    mobile_number = models.CharField(max_length=15)
    email = models.EmailField(blank=True)
    training_document = models.FileField(
        upload_to='unit_leaders/training_docs/',
        blank=True,
        null=True,
        validators=[validate_document_file],
    )
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        db_table = 'unit_leaders'
        ordering = ['full_name']
        indexes = [models.Index(fields=['school', 'is_active'])]

    def __str__(self):
        return f'{self.full_name} ({self.school.name})'
