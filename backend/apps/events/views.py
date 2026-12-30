from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404, redirect, render

from apps.accounts.models import UserRole
from apps.core.permissions import admin_role_required, role_required, scope_queryset
from apps.events.forms import CensusRecordForm, CertificateForm, EventAttendanceForm, EventForm
from apps.events.models import CensusRecord, Certificate, Event, EventAttendance
from apps.masters.models import School
from apps.membership.models import Member


@admin_role_required
def event_list(request):
    qs = Event.objects.all()
    paginator = Paginator(qs, 20)
    return render(request, 'events/event_list.html', {'page_obj': paginator.get_page(request.GET.get('page'))})


@admin_role_required
def event_create(request):
    form = EventForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        ev = form.save(commit=False)
        ev.created_by = request.user
        ev.save()
        messages.success(request, 'Event created successfully.')
        return redirect('events:event_list')
    return render(request, 'masters/generic_form.html', {
        'form': form, 'title': 'Create Event', 'back_url': 'events:event_list',
    })


@admin_role_required
def event_attendance(request, pk):
    event = get_object_or_404(Event, pk=pk)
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


@role_required(UserRole.STATE_ADMIN, UserRole.SCHOOL)
def census_create(request):
    form = CensusRecordForm(request.POST or None)
    if request.user.role == UserRole.SCHOOL and request.user.school_id:
        form.fields['school'].queryset = School.objects.filter(pk=request.user.school_id)
    else:
        form.fields['school'].queryset = School.objects.filter(is_active=True)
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
