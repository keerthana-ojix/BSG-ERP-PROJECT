from django.core.cache import cache

from apps.accounts.models import UserRole
from apps.communication.models import ScrollingAnnouncement, SupportTicket, TicketStatus


def announcements_context(request):
    announcements = cache.get('bsg_scrolling_announcements')
    if announcements is None:
        try:
            announcements = list(ScrollingAnnouncement.objects.filter(is_active=True)[:10])
            cache.set('bsg_scrolling_announcements', announcements, 60)
        except Exception:
            announcements = []

    unread_tickets = 0
    try:
        user = getattr(request, 'user', None)
        if user and user.is_authenticated:
            if user.is_state_admin:
                unread_tickets = SupportTicket.objects.filter(is_read_by_admin=False).exclude(status=TicketStatus.CLOSED).count()
            elif user.role == UserRole.DISTRICT_ASSOC and user.district_association_id:
                unread_tickets = SupportTicket.objects.filter(
                    district_association_id=user.district_association_id, is_read_by_admin=False
                ).exclude(status=TicketStatus.CLOSED).count()
            elif user.role == UserRole.LOCAL_ASSOC and user.local_association_id:
                unread_tickets = SupportTicket.objects.filter(
                    local_association_id=user.local_association_id, is_read_by_admin=False
                ).exclude(status=TicketStatus.CLOSED).count()
            elif user.role == UserRole.SCHOOL and user.school_id:
                unread_tickets = SupportTicket.objects.filter(
                    school_id=user.school_id, is_read_by_admin=False
                ).exclude(status=TicketStatus.CLOSED).count()
            else:
                unread_tickets = SupportTicket.objects.filter(
                    created_by=user, is_read_by_user=False
                ).exclude(status=TicketStatus.CLOSED).count()
    except Exception:
        unread_tickets = 0

    return {
        'scrolling_announcements': announcements,
        'unread_tickets_count': unread_tickets,
    }
