from django.conf import settings
from django.contrib.contenttypes.fields import GenericForeignKey
from django.contrib.contenttypes.models import ContentType
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone


class ApprovalStatus(models.TextChoices):
    PENDING_SCHOOL = 'pending_school', 'Pending School Review'
    PENDING_LOCAL = 'pending_local', 'Pending Local Association'
    PENDING_DISTRICT = 'pending_district', 'Pending District Association'
    PENDING_STATE = 'pending_state', 'Pending State / Super Admin'
    APPROVED = 'approved', 'Approved / Active'
    REJECTED = 'rejected', 'Rejected'


class ApprovalAction(models.TextChoices):
    SUBMITTED = 'submitted', 'Submitted'
    APPROVED = 'approved', 'Approved'
    REJECTED = 'rejected', 'Rejected'


class ApprovalHistory(models.Model):
    content_type = models.ForeignKey(ContentType, on_delete=models.CASCADE)
    object_id = models.CharField(max_length=64)
    target = GenericForeignKey('content_type', 'object_id')

    stage = models.CharField(max_length=32)
    action = models.CharField(max_length=20, choices=ApprovalAction.choices)
    from_status = models.CharField(max_length=32, blank=True)
    to_status = models.CharField(max_length=32)
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='approval_actions',
    )
    remarks = models.TextField(blank=True)
    submitted_at = models.DateTimeField(null=True, blank=True)
    reviewed_at = models.DateTimeField(default=timezone.now)

    class Meta:
        db_table = 'approval_histories'
        ordering = ['-reviewed_at', '-id']
        indexes = [
            models.Index(fields=['content_type', 'object_id', 'reviewed_at']),
        ]

    def __str__(self):
        return f'{self.content_type} #{self.object_id} - {self.action} ({self.to_status})'


def validate_image_file(value):
    allowed_exts = ('.jpg', '.jpeg', '.png', '.webp')
    name = value.name.lower()
    if not any(name.endswith(ext) for ext in allowed_exts):
        raise ValidationError('Only JPG, JPEG, PNG, or WEBP image files are allowed.')
    if value.size > 5 * 1024 * 1024:
        raise ValidationError('Image file size must not exceed 5 MB.')


def validate_document_file(value):
    allowed_exts = ('.pdf', '.jpg', '.jpeg', '.png')
    name = value.name.lower()
    if not any(name.endswith(ext) for ext in allowed_exts):
        raise ValidationError('Only PDF, JPG, JPEG, or PNG files are allowed.')
    if value.size > 10 * 1024 * 1024:
        raise ValidationError('Document file size must not exceed 10 MB.')


def record_approval_history(obj, *, stage, action, from_status, to_status, user=None, remarks='', submitted_at=None):
    ct = ContentType.objects.get_for_model(obj.__class__)
    return ApprovalHistory.objects.create(
        content_type=ct,
        object_id=str(obj.pk),
        stage=stage,
        action=action,
        from_status=from_status,
        to_status=to_status,
        reviewed_by=user,
        remarks=remarks,
        submitted_at=submitted_at,
    )


def get_approval_history(obj):
    ct = ContentType.objects.get_for_model(obj.__class__)
    return ApprovalHistory.objects.filter(content_type=ct, object_id=str(obj.pk)).select_related('reviewed_by')
