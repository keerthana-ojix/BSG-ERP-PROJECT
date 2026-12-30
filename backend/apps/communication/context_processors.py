from apps.communication.models import ScrollingAnnouncement


def announcements_context(request):
    try:
        announcements = list(ScrollingAnnouncement.objects.filter(is_active=True)[:10])
    except Exception:
        announcements = []
    return {'scrolling_announcements': announcements}
