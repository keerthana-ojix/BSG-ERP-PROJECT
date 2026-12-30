from django.conf import settings
from django.db import models
from django.utils import timezone

from apps.core.models import ApprovalStatus, validate_document_file, validate_image_file
from apps.masters.models import DistrictAssociation, Group, LocalAssociation, School


class GenderChoices(models.TextChoices):
    MALE = 'male', 'Male'
    FEMALE = 'female', 'Female'
    OTHER = 'other', 'Other'


class PublicRegistration(models.Model):
    school = models.ForeignKey(School, on_delete=models.PROTECT, related_name='public_registrations')
    group = models.ForeignKey(Group, on_delete=models.PROTECT, related_name='public_registrations', null=True, blank=True)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='public_registrations'
    )
    full_name = models.CharField(max_length=150)
    mobile_number = models.CharField(max_length=15)
    email = models.EmailField(blank=True)
    date_of_birth = models.DateField(null=True, blank=True)
    gender = models.CharField(max_length=10, choices=GenderChoices.choices, default=GenderChoices.MALE)
    guardian_name = models.CharField(max_length=150, blank=True)
    address = models.TextField(blank=True)
    photo = models.ImageField(
        upload_to='registrations/photos/', blank=True, null=True, validators=[validate_image_file]
    )
    id_document = models.FileField(
        upload_to='registrations/id_docs/', blank=True, null=True, validators=[validate_document_file]
    )

    status = models.CharField(
        max_length=32,
        choices=ApprovalStatus.choices,
        default=ApprovalStatus.PENDING_SCHOOL,
        db_index=True,
    )
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='reviewed_registrations'
    )
    review_remarks = models.TextField(blank=True)
    submitted_at = models.DateTimeField(default=timezone.now)
    reviewed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'public_registrations'
        ordering = ['-submitted_at']
        indexes = [models.Index(fields=['school', 'status'])]

    def __str__(self):
        return f'{self.full_name} ({self.school.name})'


class Member(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='member_profile'
    )
    public_registration = models.OneToOneField(
        PublicRegistration, on_delete=models.SET_NULL, null=True, blank=True, related_name='member_record'
    )
    school = models.ForeignKey(School, on_delete=models.PROTECT, related_name='members')
    local_association = models.ForeignKey(LocalAssociation, on_delete=models.PROTECT, related_name='members')
    district_association = models.ForeignKey(DistrictAssociation, on_delete=models.PROTECT, related_name='members')
    group = models.ForeignKey(Group, on_delete=models.PROTECT, related_name='members', null=True, blank=True)

    member_code = models.CharField(max_length=50, unique=True, null=True, blank=True)
    full_name = models.CharField(max_length=150)
    mobile_number = models.CharField(max_length=15, db_index=True)
    email = models.EmailField(blank=True)
    date_of_birth = models.DateField(null=True, blank=True)
    gender = models.CharField(max_length=10, choices=GenderChoices.choices, default=GenderChoices.MALE)
    guardian_name = models.CharField(max_length=150, blank=True)
    address = models.TextField(blank=True)

    photo = models.ImageField(
        upload_to='members/photos/', blank=True, null=True, validators=[validate_image_file]
    )
    id_document = models.FileField(
        upload_to='members/id_docs/', blank=True, null=True, validators=[validate_document_file]
    )
    is_existing_member = models.BooleanField(default=False)

    approval_status = models.CharField(
        max_length=32,
        choices=ApprovalStatus.choices,
        default=ApprovalStatus.PENDING_LOCAL,
        db_index=True,
    )
    is_active = models.BooleanField(default=False, db_index=True)
    submitted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='submitted_members'
    )
    submitted_at = models.DateTimeField(default=timezone.now)
    approved_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'members'
        ordering = ['full_name']
        indexes = [
            models.Index(fields=['school', 'approval_status']),
            models.Index(fields=['local_association', 'approval_status']),
            models.Index(fields=['district_association', 'approval_status']),
        ]

    def __str__(self):
        return f'{self.full_name} ({self.school.name})'
