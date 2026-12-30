from django.contrib import admin
from apps.events.models import CensusRecord, Certificate, Event, EventAttendance

admin.site.register([Event, EventAttendance, CensusRecord, Certificate])
