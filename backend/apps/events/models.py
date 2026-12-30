from django.conf import settings
from django.db import models
from django.utils import timezone

from apps.core.models import validate_document_file
from apps.masters.models import DistrictAssociation, Group, LocalAssociation, School
from apps.membership.models import Member


class Event(models.Model):
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    event_date = models.DateField(db_index=True)
    end_date = models.DateField(null=True, blank=True)
    venue = models.CharField(max_length=200, blank=True)
    district_association = models.ForeignKey(
        DistrictAssociation, on_delete=models.SET_NULL, null=True, blank=True, related_name='events'
    )
    local_association = models.ForeignKey(
        LocalAssociation, on_delete=models.SET_NULL, null=True, blank=True, related_name='events'
    )
    school = models.ForeignKey(School, on_delete=models.SET_NULL, null=True, blank=True, related_name='events')
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='created_events'
    )
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        db_table = 'events'
        ordering = ['-event_date']

    def __str__(self):
        return f'{self.title} ({self.event_date})'


class AttendanceStatus(models.TextChoices):
    PRESENT = 'present', 'Present'
    ABSENT = 'absent', 'Absent'


class EventAttendance(models.Model):
    event = models.ForeignKey(Event, on_delete=models.CASCADE, related_name='attendances')
    member = models.ForeignKey(Member, on_delete=models.CASCADE, related_name='event_attendances')
    status = models.CharField(max_length=15, choices=AttendanceStatus.choices, default=AttendanceStatus.PRESENT)
    remarks = models.CharField(max_length=255, blank=True)
    marked_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='marked_attendances'
    )
    marked_at = models.DateTimeField(default=timezone.now)

    class Meta:
        db_table = 'event_attendances'
        unique_together = ('event', 'member')
        ordering = ['member__full_name']

    def __str__(self):
        return f'{self.event.title} - {self.member.full_name} ({self.status})'


class CensusRecord(models.Model):
    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name='census_records')
    local_association = models.ForeignKey(LocalAssociation, on_delete=models.PROTECT, related_name='census_records')
    district_association = models.ForeignKey(
        DistrictAssociation, on_delete=models.PROTECT, related_name='census_records'
    )
    census_year = models.PositiveIntegerField(db_index=True)
    group = models.ForeignKey(Group, on_delete=models.SET_NULL, null=True, blank=True, related_name='census_records')
    total_boys = models.PositiveIntegerField(default=0)
    total_girls = models.PositiveIntegerField(default=0)
    total_unit_leaders = models.PositiveIntegerField(default=0)
    remarks = models.TextField(blank=True)
    submitted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='submitted_census'
    )
    submitted_at = models.DateTimeField(default=timezone.now)

    class Meta:
        db_table = 'census_records'
        ordering = ['-census_year', 'school__name']
        indexes = [models.Index(fields=['school', 'census_year'])]

    @property
    def total_members(self):
        return self.total_boys + self.total_girls

    def __str__(self):
        return f'{self.school.name} - {self.census_year}'


class Certificate(models.Model):
    member = models.ForeignKey(Member, on_delete=models.CASCADE, related_name='certificates')
    title = models.CharField(max_length=200)
    certificate_number = models.CharField(max_length=80, blank=True)
    issued_date = models.DateField(null=True, blank=True)
    certificate_file = models.FileField(
        upload_to='certificates/',
        validators=[validate_document_file],
    )
    remarks = models.TextField(blank=True)
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='uploaded_certificates'
    )
    uploaded_at = models.DateTimeField(default=timezone.now)

    class Meta:
        db_table = 'certificates'
        ordering = ['-uploaded_at']

    def __str__(self):
        return f'{self.title} - {self.member.full_name}'
