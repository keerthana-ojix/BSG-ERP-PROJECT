from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from apps.accounts.models import UserRole
from apps.core.permissions import admin_role_required, role_required, scope_queryset
from apps.events.forms import CensusRecordForm, CertificateForm, EventAttendanceForm, EventForm
from apps.events.models import CensusRecord, Certificate, Event, EventAttendance
from apps.masters.models import DistrictAssociation, LocalAssociation, School
from apps.membership.models import Member


def _scoped_events(user):
    qs = Event.objects.all()
    if user.is_state_admin:
        return qs
    if user.role == UserRole.DISTRICT_ASSOC and user.district_association_id:
        return qs.filter(
            Q(district_association__isnull=True, local_association__isnull=True, school__isnull=True)
            | Q(district_association_id=user.district_association_id)
        )
    if user.role == UserRole.LOCAL_ASSOC and user.local_association_id:
        return qs.filter(
            Q(district_association__isnull=True, local_association__isnull=True, school__isnull=True)
            | Q(district_association_id=user.district_association_id, local_association__isnull=True, school__isnull=True)
            | Q(local_association_id=user.local_association_id)
        )
    if user.role == UserRole.SCHOOL and user.school_id:
        return qs.filter(
            Q(district_association__isnull=True, local_association__isnull=True, school__isnull=True)
            | Q(district_association_id=user.district_association_id, local_association__isnull=True, school__isnull=True)
            | Q(local_association_id=user.local_association_id, school__isnull=True)
            | Q(school_id=user.school_id)
        )
    return qs.none()


def _configure_event_form_scope(form, user):
    if user.role == UserRole.DISTRICT_ASSOC and user.district_association_id:
        form.fields['district_association'].queryset = DistrictAssociation.objects.filter(pk=user.district_association_id)
        form.fields['district_association'].initial = user.district_association_id
        form.fields['local_association'].queryset = LocalAssociation.objects.filter(
            district_association_id=user.district_association_id
        )
        form.fields['school'].queryset = School.objects.filter(district_association_id=user.district_association_id)
    elif user.role == UserRole.LOCAL_ASSOC and user.local_association_id:
        form.fields['district_association'].queryset = DistrictAssociation.objects.filter(pk=user.district_association_id)
        form.fields['district_association'].initial = user.district_association_id
        form.fields['local_association'].queryset = LocalAssociation.objects.filter(pk=user.local_association_id)
        form.fields['local_association'].initial = user.local_association_id
        form.fields['school'].queryset = School.objects.filter(local_association_id=user.local_association_id)
    elif user.role == UserRole.SCHOOL and user.school_id:
        form.fields['district_association'].queryset = DistrictAssociation.objects.filter(pk=user.district_association_id)
        form.fields['district_association'].initial = user.district_association_id
        form.fields['local_association'].queryset = LocalAssociation.objects.filter(pk=user.local_association_id)
        form.fields['local_association'].initial = user.local_association_id
        form.fields['school'].queryset = School.objects.filter(pk=user.school_id)
        form.fields['school'].initial = user.school_id


@admin_role_required
def event_list(request):
    qs = _scoped_events(request.user)
    paginator = Paginator(qs, 20)
    return render(request, 'events/event_list.html', {'page_obj': paginator.get_page(request.GET.get('page'))})


@admin_role_required
def event_create(request):
    form = EventForm(request.POST or None)
    _configure_event_form_scope(form, request.user)
    if request.method == 'POST' and form.is_valid():
        ev = form.save(commit=False)
        if request.user.role == UserRole.DISTRICT_ASSOC:
            ev.district_association_id = request.user.district_association_id
        elif request.user.role == UserRole.LOCAL_ASSOC:
            ev.district_association_id = request.user.district_association_id
            ev.local_association_id = request.user.local_association_id
        elif request.user.role == UserRole.SCHOOL:
            ev.district_association_id = request.user.district_association_id
            ev.local_association_id = request.user.local_association_id
            ev.school_id = request.user.school_id
        ev.created_by = request.user
        ev.save()
        messages.success(request, 'Event created successfully.')
        return redirect('events:event_list')
    return render(request, 'masters/generic_form.html', {
        'form': form, 'title': 'Create Event', 'back_url': 'events:event_list',
    })


@admin_role_required
def event_edit(request, pk):
    ev = get_object_or_404(_scoped_events(request.user), pk=pk)
    if not request.user.is_state_admin and ev.created_by_id != request.user.pk:
        raise PermissionDenied('You can only edit events you created.')
    form = EventForm(request.POST or None, instance=ev)
    _configure_event_form_scope(form, request.user)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Event updated.')
        return redirect('events:event_list')
    return render(request, 'masters/generic_form.html', {
        'form': form, 'title': f'Edit Event: {ev.title}', 'back_url': 'events:event_list',
    })


@admin_role_required
@require_POST
def event_delete(request, pk):
    ev = get_object_or_404(_scoped_events(request.user), pk=pk)
    if not request.user.is_state_admin and ev.created_by_id != request.user.pk:
        raise PermissionDenied('You can only delete events you created.')
    ev.delete()
    messages.success(request, f'Event "{ev.title}" deleted.')
    return redirect('events:event_list')


@admin_role_required
def event_attendance(request, pk):
    event = get_object_or_404(_scoped_events(request.user), pk=pk)
    form = EventAttendanceForm(request.POST or None)
    form.fields['member'].queryset = scope_queryset(
        Member.objects.filter(is_active=True),
        request.user,
        district_field='district_association_id',
        local_field='local_association_id',
        school_field='school_id',
    )
    if request.method == 'POST' and form.is_valid():
        att, _ = EventAttendance.objects.update_or_create(
            event=event,
            member=form.cleaned_data['member'],
            defaults={
                'status': form.cleaned_data['status'],
                'remarks': form.cleaned_data['remarks'],
                'marked_by': request.user,
            },
        )
        messages.success(request, f'Attendance saved for {att.member.full_name}.')
        return redirect('events:event_attendance', pk=event.pk)

    attendances = scope_queryset(
        EventAttendance.objects.filter(event=event).select_related('member__school'),
        request.user,
        district_field='member__district_association_id',
        local_field='member__local_association_id',
        school_field='member__school_id',
    )
    return render(request, 'events/event_attendance.html', {
        'event': event,
        'form': form,
        'attendances': attendances,
    })


@admin_role_required
def census_list(request):
    qs = scope_queryset(
        CensusRecord.objects.select_related('school', 'local_association', 'district_association', 'group'),
        request.user,
        district_field='district_association_id',
        local_field='local_association_id',
        school_field='school_id',
    )
    year = request.GET.get('year', '').strip()
    if year:
        qs = qs.filter(census_year=year)
    paginator = Paginator(qs, 20)
    return render(request, 'events/census_list.html', {
        'page_obj': paginator.get_page(request.GET.get('page')),
        'year': year,
    })


@role_required(UserRole.SCHOOL)
def census_create(request):
    form = CensusRecordForm(request.POST or None)
    if request.user.school_id:
        form.fields['school'].queryset = School.objects.filter(pk=request.user.school_id)
        form.fields['school'].initial = request.user.school_id
    if request.method == 'POST' and form.is_valid():
        rec = form.save(commit=False)
        if request.user.role == UserRole.SCHOOL:
            rec.school = request.user.school
        rec.local_association = rec.school.local_association
        rec.district_association = rec.school.district_association
        rec.submitted_by = request.user
        rec.save()
        messages.success(request, 'Census record saved.')
        return redirect('events:census_list')
    return render(request, 'masters/generic_form.html', {
        'form': form, 'title': 'Submit Census Entry', 'back_url': 'events:census_list',
    })


@login_required
def certificate_list(request):
    qs = scope_queryset(
        Certificate.objects.select_related('member__school'),
        request.user,
        district_field='member__district_association_id',
        local_field='member__local_association_id',
        school_field='member__school_id',
        member_field='member_id',
    )
    paginator = Paginator(qs, 20)
    return render(request, 'events/certificate_list.html', {
        'page_obj': paginator.get_page(request.GET.get('page')),
    })


@admin_role_required
def certificate_create(request):
    form = CertificateForm(request.POST or None, request.FILES or None)
    form.fields['member'].queryset = scope_queryset(
        Member.objects.filter(is_active=True),
        request.user,
        district_field='district_association_id',
        local_field='local_association_id',
        school_field='school_id',
    )
    if request.method == 'POST' and form.is_valid():
        cert = form.save(commit=False)
        cert.uploaded_by = request.user
        cert.save()
        messages.success(request, 'Certificate uploaded.')
        return redirect('events:certificate_list')
    return render(request, 'masters/generic_form.html', {
        'form': form, 'title': 'Upload Certificate', 'back_url': 'events:certificate_list', 'is_multipart': True,
    })
