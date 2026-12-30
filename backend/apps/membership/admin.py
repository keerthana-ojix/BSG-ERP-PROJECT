from django.contrib import admin
from apps.membership.models import Member, PublicRegistration


@admin.register(PublicRegistration)
class PublicRegistrationAdmin(admin.ModelAdmin):
    list_display = ('id', 'full_name', 'mobile_number', 'school', 'status', 'submitted_at')


@admin.register(Member)
class MemberAdmin(admin.ModelAdmin):
    list_display = ('id', 'full_name', 'mobile_number', 'school', 'local_association', 'district_association', 'approval_status', 'is_active')
    list_filter = ('approval_status', 'is_active')
