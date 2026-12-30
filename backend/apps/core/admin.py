from django.contrib import admin
from apps.core.models import ApprovalHistory


@admin.register(ApprovalHistory)
class ApprovalHistoryAdmin(admin.ModelAdmin):
    list_display = ('id', 'content_type', 'object_id', 'stage', 'action', 'from_status', 'to_status', 'reviewed_by', 'reviewed_at')
    list_filter = ('stage', 'action')
