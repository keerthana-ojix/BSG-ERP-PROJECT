from django import forms

from apps.communication.models import (
    Circular, CircularCategory, Committee, GalleryItem, Publication,
    ScrollingAnnouncement, SupportTicket, TicketReply,
)
from apps.masters.forms import StyledModelForm


class CircularCategoryForm(StyledModelForm):
    class Meta:
        model = CircularCategory
        fields = ['name', 'is_active']


class CircularForm(StyledModelForm):
    class Meta:
        model = Circular
        fields = ['category', 'title', 'description', 'attachment', 'is_active']
        widgets = {'description': forms.Textarea(attrs={'rows': 3, 'class': 'form-control'})}


class GalleryItemForm(StyledModelForm):
    class Meta:
        model = GalleryItem
        fields = ['title', 'image', 'caption', 'is_active']
        widgets = {'caption': forms.Textarea(attrs={'rows': 2, 'class': 'form-control'})}


class PublicationForm(StyledModelForm):
    class Meta:
        model = Publication
        fields = ['title', 'description', 'file', 'is_active']
        widgets = {'description': forms.Textarea(attrs={'rows': 2, 'class': 'form-control'})}


class CommitteeForm(StyledModelForm):
    class Meta:
        model = Committee
        fields = ['name', 'purpose', 'members_info', 'is_active']
        widgets = {
            'purpose': forms.Textarea(attrs={'rows': 2, 'class': 'form-control'}),
            'members_info': forms.Textarea(attrs={'rows': 2, 'class': 'form-control'}),
        }


class ScrollingAnnouncementForm(StyledModelForm):
    class Meta:
        model = ScrollingAnnouncement
        fields = ['text', 'link_url', 'display_order', 'is_active']


class SupportTicketForm(StyledModelForm):
    class Meta:
        model = SupportTicket
        fields = ['subject', 'description', 'attachment']
        widgets = {'description': forms.Textarea(attrs={'rows': 3, 'class': 'form-control'})}


class TicketReplyForm(StyledModelForm):
    class Meta:
        model = TicketReply
        fields = ['message', 'attachment']
        widgets = {'message': forms.Textarea(attrs={'rows': 2, 'class': 'form-control', 'placeholder': 'Write a reply...'})}
