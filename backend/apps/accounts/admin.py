from django.contrib import admin
from apps.accounts.models import User


@admin.register(User)
class UserAdmin(admin.ModelAdmin):
    list_display = ('id', 'mobile_number', 'full_name', 'role', 'district_association', 'local_association', 'school', 'is_active')
    list_filter = ('role', 'is_active')
    search_fields = ('mobile_number', 'full_name')
