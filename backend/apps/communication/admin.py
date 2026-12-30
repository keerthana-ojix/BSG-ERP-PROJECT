from django.contrib import admin
from apps.communication.models import (
    Circular, CircularCategory, Committee, GalleryItem, Publication,
    ScrollingAnnouncement, SupportTicket, TicketReply,
)

admin.site.register([CircularCategory, Circular, GalleryItem, Publication, Committee, ScrollingAnnouncement, SupportTicket, TicketReply])
