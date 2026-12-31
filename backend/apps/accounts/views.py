from django.contrib import messages
from django.contrib.auth import login, logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.http import require_POST

from apps.accounts.forms import ERPPasswordChangeForm, MobileLoginForm, UserCreateForm, UserUpdateForm
from apps.accounts.models import User, UserRole
from apps.communication.models import Circular, SupportTicket, TicketStatus
from apps.core.models import ApprovalHistory, ApprovalStatus
from apps.core.permissions import admin_role_required, role_required, scope_queryset, state_admin_required
from apps.events.models import Certificate, Event, EventAttendance
from apps.exams.models import ExamRequest, MemberAchievement, MemberBadge
from apps.masters.models import District, DistrictAssociation, LocalAssociation, School, UnitLeader
from apps.membership.models import Member, PublicRegistration


@never_cache
@ensure_csrf_cookie
def login_view(request):
    if request.user.is_authenticated:
        return redirect('accounts:dashboard_redirect')
    form = MobileLoginForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        user = form.cleaned_data['user']
        login(request, user)
        request.session['erp_user_id'] = str(user.pk)
        request.session['erp_user_name'] = user.full_name
        request.session['erp_role'] = user.role
        request.session['erp_linked_record_id'] = str(user.linked_record_id)
        messages.success(request, f'Welcome back, {user.full_name}.')
        return redirect('accounts:dashboard_redirect')
    return render(request, 'accounts/login.html', {'form': form})


@require_POST
def logout_view(request):
    logout(request)
    return redirect('accounts:login')


@login_required
def dashboard_redirect(request):
    if request.user.role == UserRole.MEMBER:
        return redirect('accounts:member_dashboard')
    return redirect('accounts:admin_dashboard')


@admin_role_required
def admin_dashboard(request):
    user = request.user
    schools_qs = scope_queryset(
        School.objects.all(), user,
        district_field='district_association_id',
        local_field='local_association_id',
        school_field='pk',
    )
    members_qs = scope_queryset(
        Member.objects.all(), user,
        district_field='district_association_id',
        local_field='local_association_id',
        school_field='school_id',
    )
    exam_req_qs = scope_queryset(
        ExamRequest.objects.all(), user,
        district_field='member__district_association_id',
        local_field='member__local_association_id',
        school_field='member__school_id',
    )
    badge_qs = scope_queryset(
        MemberBadge.objects.all(), user,
        district_field='member__district_association_id',
        local_field='member__local_association_id',
        school_field='member__school_id',
    )
    ach_qs = scope_queryset(
        MemberAchievement.objects.all(), user,
        district_field='member__district_association_id',
        local_field='member__local_association_id',
        school_field='member__school_id',
    )

    pending_stage = (
        ApprovalStatus.PENDING_STATE if user.is_state_admin
        else ApprovalStatus.PENDING_DISTRICT if user.role == UserRole.DISTRICT_ASSOC
        else ApprovalStatus.PENDING_LOCAL if user.role == UserRole.LOCAL_ASSOC
        else '__none__'
    )
    pending_public_regs_list = (
        PublicRegistration.objects.filter(school_id=user.school_id, status=ApprovalStatus.PENDING_SCHOOL).select_related('school')[:5]
        if user.role == UserRole.SCHOOL
        else PublicRegistration.objects.filter(status=ApprovalStatus.PENDING_SCHOOL).select_related('school')[:5]
        if user.is_state_admin
        else []
    )
    pending_schools_list = (
        schools_qs.filter(approval_status=pending_stage).select_related('local_association', 'district_association')[:5]
        if user.role in (UserRole.STATE_ADMIN, UserRole.DISTRICT_ASSOC) or user.is_superuser
        else []
    )
    pending_members_list = (
        members_qs.filter(approval_status=pending_stage).select_related('school')[:5]
        if user.role != UserRole.SCHOOL
        else []
    )
    pending_exams_list = (
        exam_req_qs.filter(approval_status=pending_stage).select_related('exam', 'member')[:5]
        if user.role != UserRole.SCHOOL
        else []
    )
    pending_badges_list = (
        badge_qs.filter(approval_status=pending_stage).select_related('badge', 'member')[:5]
        if user.role != UserRole.SCHOOL
        else []
    )
    pending_local_assocs_list = (
        LocalAssociation.objects.filter(approval_status=ApprovalStatus.PENDING_STATE).select_related('district_association')[:5]
        if user.is_state_admin
        else []
    )
    unit_leaders_count = (
        UnitLeader.objects.filter(school_id=user.school_id, is_active=True).count()
        if user.role == UserRole.SCHOOL
        else UnitLeader.objects.filter(is_active=True).count()
        if user.is_state_admin
        else None
    )
    certificates_count = (
        Certificate.objects.filter(member__school_id=user.school_id).count()
        if user.role == UserRole.SCHOOL
        else None
    )

    context = {
        'total_districts': District.objects.filter(is_active=True).count() if user.is_state_admin else None,
        'total_district_assocs': DistrictAssociation.objects.filter(is_active=True).count() if user.is_state_admin else None,
        'total_local_assocs': (
            LocalAssociation.objects.filter(is_active=True).count()
            if user.is_state_admin
            else LocalAssociation.objects.filter(district_association_id=user.district_association_id, is_active=True).count()
            if user.role == UserRole.DISTRICT_ASSOC
            else None
        ),
        'total_schools': schools_qs.filter(is_active=True).count(),
        'total_members': members_qs.filter(is_active=True).count(),
        'unit_leaders_count': unit_leaders_count,
        'certificates_count': certificates_count,
        'pending_public_regs': (
            PublicRegistration.objects.filter(school_id=user.school_id, status=ApprovalStatus.PENDING_SCHOOL).count()
            if user.role == UserRole.SCHOOL
            else PublicRegistration.objects.filter(status=ApprovalStatus.PENDING_SCHOOL).count()
            if user.is_state_admin
            else 0
        ),
        'pending_members': members_qs.filter(approval_status=pending_stage).count(),
        'pending_exams': exam_req_qs.exclude(approval_status__in=[ApprovalStatus.APPROVED, ApprovalStatus.REJECTED]).count(),
        'pending_badges': badge_qs.exclude(approval_status__in=[ApprovalStatus.APPROVED, ApprovalStatus.REJECTED]).count(),
        'pending_achievements': ach_qs.filter(approval_status=pending_stage).count(),
        'active_achievements': ach_qs.filter(is_active=True).count(),
        'pending_public_regs_list': pending_public_regs_list,
        'pending_schools_list': pending_schools_list,
        'pending_members_list': pending_members_list,
        'pending_exams_list': pending_exams_list,
        'pending_badges_list': pending_badges_list,
        'pending_local_assocs_list': pending_local_assocs_list,
        'recent_activity': ApprovalHistory.objects.select_related('reviewed_by')[:8] if user.is_state_admin else [],
        'upcoming_events': Event.objects.filter(is_active=True)[:5],
        'recent_circulars': Circular.objects.filter(is_active=True)[:5],
    }
    return render(request, 'accounts/admin_dashboard.html', context)


@role_required(UserRole.MEMBER)
def member_dashboard(request):
    member = getattr(request.user, 'member_profile', None)
    badges = MemberBadge.objects.filter(member=member, is_active=True).select_related('badge') if member else []
    achievements = MemberAchievement.objects.filter(member=member, is_active=True).select_related('achievement') if member else []
    certificates = Certificate.objects.filter(member=member) if member else []
    tickets = SupportTicket.objects.filter(created_by=request.user).exclude(status=TicketStatus.CLOSED)[:5]
    attendances = EventAttendance.objects.filter(member=member).select_related('event')[:5] if member else []
    approved_exams = (
        ExamRequest.objects.filter(member=member, approval_status=ApprovalStatus.APPROVED).select_related('exam')
        if member else []
    )
    upcoming_events = (
        Event.objects.filter(is_active=True).filter(
            Q(district_association__isnull=True, local_association__isnull=True, school__isnull=True)
            | Q(district_association_id=member.district_association_id, local_association__isnull=True, school__isnull=True)
            | Q(local_association_id=member.local_association_id, school__isnull=True)
            | Q(school_id=member.school_id)
        )[:5]
        if member else []
    )
    return render(request, 'accounts/member_dashboard.html', {
        'member': member,
        'badges': badges,
        'achievements': achievements,
        'certificates': certificates,
        'tickets': tickets,
        'attendances': attendances,
        'approved_exams': approved_exams,
        'upcoming_events': upcoming_events,
        'recent_circulars': Circular.objects.filter(is_active=True)[:5],
    })


@state_admin_required
def user_list(request):
    q = request.GET.get('q', '').strip()
    role = request.GET.get('role', '').strip()
    qs = User.objects.select_related('district_association', 'local_association', 'school').all()
    if q:
        qs = qs.filter(Q(full_name__icontains=q) | Q(mobile_number__icontains=q) | Q(email__icontains=q))
    if role:
        qs = qs.filter(role=role)
    paginator = Paginator(qs, 20)
    page_obj = paginator.get_page(request.GET.get('page'))
    return render(request, 'accounts/user_list.html', {
        'page_obj': page_obj,
        'q': q,
        'selected_role': role,
        'roles': UserRole.choices,
    })


@state_admin_required
def user_create(request):
    form = UserCreateForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'User account created successfully.')
        return redirect('accounts:user_list')
    return render(request, 'accounts/user_form.html', {'form': form, 'title': 'Create User Account'})


@state_admin_required
def user_edit(request, pk):
    target_user = get_object_or_404(User, pk=pk)
    form = UserUpdateForm(request.POST or None, instance=target_user)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'User account updated successfully.')
        return redirect('accounts:user_list')
    return render(request, 'accounts/user_form.html', {'form': form, 'title': f'Edit User: {target_user.full_name}'})


@state_admin_required
@require_POST
def user_toggle_active(request, pk):
    target_user = get_object_or_404(User, pk=pk)
    if target_user == request.user:
        messages.error(request, 'You cannot deactivate your own active session account.')
        return redirect('accounts:user_list')
    target_user.is_active = not target_user.is_active
    target_user.save(update_fields=['is_active'])
    state_label = 'activated' if target_user.is_active else 'deactivated'
    messages.success(request, f'User {target_user.full_name} {state_label}.')
    return redirect('accounts:user_list')


@login_required
def password_change_view(request):
    form = ERPPasswordChangeForm(request.user, request.POST or None)
    if request.method == 'POST' and form.is_valid():
        user = form.save()
        update_session_auth_hash(request, user)
        messages.success(request, 'Your password has been updated.')
        return redirect('accounts:dashboard_redirect')
    return render(request, 'accounts/password_change.html', {'form': form})
