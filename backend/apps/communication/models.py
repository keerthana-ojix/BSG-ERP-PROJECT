from django.conf import settings
from django.db import models
from django.utils import timezone

from apps.core.models import validate_document_file, validate_image_file
from apps.masters.models import DistrictAssociation, LocalAssociation, School


class CircularCategory(models.Model):
    name = models.CharField(max_length=120, unique=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = 'circular_categories'
        verbose_name_plural = 'Circular Categories'
        ordering = ['name']

    def __str__(self):
        return self.name


class Circular(models.Model):
    category = models.ForeignKey(CircularCategory, on_delete=models.PROTECT, related_name='circulars')
    title = models.CharField(max_length=220)
    description = models.TextField(blank=True)
    attachment = models.FileField(
        upload_to='circulars/', blank=True, null=True, validators=[validate_document_file]
    )
    is_active = models.BooleanField(default=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='created_circulars'
    )
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        db_table = 'circulars'
        ordering = ['-created_at']
        indexes = [models.Index(fields=['category', 'created_at'])]

    def __str__(self):
        return self.title


class GalleryItem(models.Model):
    title = models.CharField(max_length=180)
    image = models.ImageField(upload_to='gallery/', validators=[validate_image_file])
    caption = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='created_gallery'
    )
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        db_table = 'gallery_items'
        ordering = ['-created_at']

    def __str__(self):
        return self.title


class Publication(models.Model):
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    file = models.FileField(upload_to='publications/', validators=[validate_document_file])
    is_active = models.BooleanField(default=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='created_publications'
    )
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        db_table = 'publications'
        ordering = ['-created_at']

    def __str__(self):
        return self.title


class Committee(models.Model):
    name = models.CharField(max_length=180)
    purpose = models.TextField(blank=True)
    members_info = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        db_table = 'committees'
        ordering = ['name']

    def __str__(self):
        return self.name


class ScrollingAnnouncement(models.Model):
    text = models.CharField(max_length=300)
    link_url = models.URLField(blank=True)
    display_order = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True, db_index=True)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        db_table = 'scrolling_announcements'
        ordering = ['display_order', '-created_at']

    def __str__(self):
        return self.text[:60]


class TicketStatus(models.TextChoices):
    OPEN = 'open', 'Open'
    IN_PROGRESS = 'in_progress', 'In Progress'
    CLOSED = 'closed', 'Closed'


class SupportTicket(models.Model):
    ticket_number = models.CharField(max_length=30, unique=True, editable=False)
    subject = models.CharField(max_length=200)
    description = models.TextField()
    attachment = models.FileField(
        upload_to='tickets/attachments/', blank=True, null=True, validators=[validate_document_file]
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='support_tickets'
    )
    school = models.ForeignKey(School, on_delete=models.SET_NULL, null=True, blank=True, related_name='tickets')
    local_association = models.ForeignKey(
        LocalAssociation, on_delete=models.SET_NULL, null=True, blank=True, related_name='tickets'
    )
    district_association = models.ForeignKey(
        DistrictAssociation, on_delete=models.SET_NULL, null=True, blank=True, related_name='tickets'
    )
    status = models.CharField(max_length=20, choices=TicketStatus.choices, default=TicketStatus.OPEN, db_index=True)
    is_read_by_admin = models.BooleanField(default=False, db_index=True)
    is_read_by_user = models.BooleanField(default=True)
    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(auto_now=True)
    closed_at = models.DateTimeField(null=True, blank=True)
    closed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='closed_tickets'
    )

    class Meta:
        db_table = 'support_tickets'
        ordering = ['-updated_at']
        indexes = [models.Index(fields=['status', 'is_read_by_admin'])]

    def save(self, *args, **kwargs):
        if not self.ticket_number:
            ts = timezone.now().strftime('%Y%m%d%H%M%S')
            super().save(*args, **kwargs)
            self.ticket_number = f'TKT-{ts}-{self.pk}'
            SupportTicket.objects.filter(pk=self.pk).update(ticket_number=self.ticket_number)
            return
        super().save(*args, **kwargs)

    def __str__(self):
        return f'{self.ticket_number} - {self.subject}'


class TicketReply(models.Model):
    ticket = models.ForeignKey(SupportTicket, on_delete=models.CASCADE, related_name='replies')
    sender = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='ticket_replies'
    )
    message = models.TextField()
    attachment = models.FileField(
        upload_to='tickets/replies/', blank=True, null=True, validators=[validate_document_file]
    )
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        db_table = 'ticket_replies'
        ordering = ['created_at']
        indexes = [models.Index(fields=['ticket', 'created_at'])]

    def __str__(self):
        return f'Reply on {self.ticket.ticket_number} by {self.sender}'
