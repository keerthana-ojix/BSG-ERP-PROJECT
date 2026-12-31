from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from apps.accounts.models import UserRole
from apps.communication.forms import (
    CircularCategoryForm, CircularForm, CommitteeForm, GalleryItemForm,
    PublicationForm, ScrollingAnnouncementForm, SupportTicketForm, TicketReplyForm,
)
from apps.communication.models import (
    Circular, CircularCategory, Committee, GalleryItem, Publication,
    ScrollingAnnouncement, SupportTicket, TicketStatus,
)
from apps.core.permissions import state_admin_required


@login_required
def circular_list(request):
    cat_id = request.GET.get('category', '').strip()
    qs = Circular.objects.select_related('category').filter(is_active=True)
    if cat_id:
        qs = qs.filter(category_id=cat_id)
    cat_form = CircularCategoryForm(request.POST if request.POST.get('form_type') == 'cat' else None)
    circ_form = CircularForm(
        request.POST if request.POST.get('form_type') == 'circular' else None,
        request.FILES if request.POST.get('form_type') == 'circular' else None,
    )
    if request.method == 'POST':
        if not request.user.is_state_admin:
            raise PermissionDenied('Only State Admin can manage circulars.')
        ft = request.POST.get('form_type')
        if ft == 'cat' and cat_form.is_valid():
            cat_form.save()
            messages.success(request, 'Circular category added.')
            return redirect('communication:circular_list')
        if ft == 'circular' and circ_form.is_valid():
            c = circ_form.save(commit=False)
            c.created_by = request.user
            c.save()
            messages.success(request, 'Circular published.')
            return redirect('communication:circular_list')

    return render(request, 'communication/circular_list.html', {
        'circulars': qs,
        'categories': CircularCategory.objects.all(),
        'selected_cat': cat_id,
        'cat_form': cat_form,
        'circ_form': circ_form,
    })


@state_admin_required
@require_POST
def circular_delete(request, pk):
    c = get_object_or_404(Circular, pk=pk)
    c.delete()
    messages.success(request, f'Circular "{c.title}" deleted.')
    return redirect('communication:circular_list')


@login_required
def gallery_list(request):
    form = GalleryItemForm(request.POST or None, request.FILES or None)
    if request.method == 'POST':
        if not request.user.is_state_admin:
            raise PermissionDenied('Only State Admin can upload gallery items.')
        if form.is_valid():
            g = form.save(commit=False)
            g.created_by = request.user
            g.save()
            messages.success(request, 'Gallery item added.')
            return redirect('communication:gallery_list')
    return render(request, 'communication/gallery_list.html', {
        'items': GalleryItem.objects.filter(is_active=True),
        'form': form,
    })


@login_required
def publication_list(request):
    form = PublicationForm(request.POST or None, request.FILES or None)
    if request.method == 'POST':
        if not request.user.is_state_admin:
            raise PermissionDenied('Only State Admin can upload publications.')
        if form.is_valid():
            p = form.save(commit=False)
            p.created_by = request.user
            p.save()
            messages.success(request, 'Publication uploaded.')
            return redirect('communication:publication_list')
    return render(request, 'communication/publication_list.html', {
        'publications': Publication.objects.filter(is_active=True),
        'form': form,
    })


@login_required
def committee_list(request):
    comm_form = CommitteeForm(request.POST if request.POST.get('form_type') == 'comm' else None)
    ann_form = ScrollingAnnouncementForm(request.POST if request.POST.get('form_type') == 'ann' else None)
    if request.method == 'POST':
        if not request.user.is_state_admin:
            raise PermissionDenied('Only State Admin can manage committees and announcements.')
        ft = request.POST.get('form_type')
        if ft == 'comm' and comm_form.is_valid():
            comm_form.save()
            messages.success(request, 'Committee added.')
            return redirect('communication:committee_list')
        if ft == 'ann' and ann_form.is_valid():
            ann_form.save()
            from django.core.cache import cache
            cache.delete('bsg_scrolling_announcements')
            messages.success(request, 'Announcement added.')
            return redirect('communication:committee_list')
    return render(request, 'communication/committee_announcement.html', {
        'committees': Committee.objects.filter(is_active=True),
        'announcements': ScrollingAnnouncement.objects.all(),
        'comm_form': comm_form,
        'ann_form': ann_form,
    })


def _scoped_tickets(user):
    qs = SupportTicket.objects.select_related('created_by', 'school', 'local_association', 'district_association')
    if user.is_state_admin:
        return qs
    if user.role == UserRole.DISTRICT_ASSOC and user.district_association_id:
        return qs.filter(district_association_id=user.district_association_id)
    if user.role == UserRole.LOCAL_ASSOC and user.local_association_id:
        return qs.filter(local_association_id=user.local_association_id)
    if user.role == UserRole.SCHOOL and user.school_id:
        return qs.filter(school_id=user.school_id)
    return qs.filter(created_by=user)


@login_required
def ticket_list(request):
    qs = _scoped_tickets(request.user)
    status = request.GET.get('status', '').strip()
    if status:
        qs = qs.filter(status=status)
    paginator = Paginator(qs, 20)
    return render(request, 'communication/ticket_list.html', {
        'page_obj': paginator.get_page(request.GET.get('page')),
        'selected_status': status,
        'status_choices': TicketStatus.choices,
    })


@login_required
def ticket_create(request):
    form = SupportTicketForm(request.POST or None, request.FILES or None)
    if request.method == 'POST' and form.is_valid():
        t = form.save(commit=False)
        t.created_by = request.user
        t.school_id = request.user.school_id
        t.local_association_id = request.user.local_association_id
        t.district_association_id = request.user.district_association_id
        t.is_read_by_user = True
        t.is_read_by_admin = False
        t.save()
        messages.success(request, f'Support Ticket {t.ticket_number} created.')
        return redirect('communication:ticket_detail', pk=t.pk)
    return render(request, 'masters/generic_form.html', {
        'form': form, 'title': 'Create Support Ticket', 'back_url': 'communication:ticket_list', 'is_multipart': True,
    })


@login_required
def ticket_detail(request, pk):
    ticket = get_object_or_404(_scoped_tickets(request.user), pk=pk)

    if request.user == ticket.created_by:
        if not ticket.is_read_by_user:
            ticket.is_read_by_user = True
            ticket.save(update_fields=['is_read_by_user'])
    elif request.user.is_admin_role:
        if not ticket.is_read_by_admin:
            ticket.is_read_by_admin = True
            ticket.save(update_fields=['is_read_by_admin'])

    reply_form = TicketReplyForm(request.POST or None, request.FILES or None)
    if request.method == 'POST':
        if ticket.status == TicketStatus.CLOSED:
            messages.error(request, 'This ticket is closed and cannot receive new replies.')
            return redirect('communication:ticket_detail', pk=ticket.pk)
        if reply_form.is_valid():
            reply = reply_form.save(commit=False)
            reply.ticket = ticket
            reply.sender = request.user
            reply.save()
            if request.user == ticket.created_by:
                ticket.is_read_by_admin = False
                ticket.is_read_by_user = True
            else:
                ticket.is_read_by_user = False
                ticket.is_read_by_admin = True
                if ticket.status == TicketStatus.OPEN:
                    ticket.status = TicketStatus.IN_PROGRESS
            ticket.save()
            messages.success(request, 'Reply posted.')
            return redirect('communication:ticket_detail', pk=ticket.pk)

    return render(request, 'communication/ticket_detail.html', {
        'ticket': ticket,
        'replies': ticket.replies.select_related('sender').all(),
        'reply_form': reply_form,
    })


@login_required
@require_POST
def ticket_close(request, pk):
    ticket = get_object_or_404(_scoped_tickets(request.user), pk=pk)
    if ticket.created_by != request.user and not request.user.is_admin_role:
        raise PermissionDenied('Not authorized to close this ticket.')
    ticket.status = TicketStatus.CLOSED
    ticket.closed_at = timezone.now()
    ticket.closed_by = request.user
    ticket.save()
    messages.success(request, f'Ticket {ticket.ticket_number} closed.')
    return redirect('communication:ticket_detail', pk=ticket.pk)


@login_required
@require_POST
def ticket_reopen(request, pk):
    ticket = get_object_or_404(_scoped_tickets(request.user), pk=pk)
    if not request.user.is_admin_role:
        raise PermissionDenied('Only administrators can reopen tickets.')
    ticket.status = TicketStatus.IN_PROGRESS
    ticket.closed_at = None
    ticket.closed_by = None
    ticket.save()
    messages.success(request, f'Ticket {ticket.ticket_number} reopened.')
    return redirect('communication:ticket_detail', pk=ticket.pk)
