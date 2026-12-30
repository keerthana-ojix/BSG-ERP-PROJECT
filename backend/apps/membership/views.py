from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from apps.accounts.models import User, UserRole
from apps.core.models import ApprovalAction, ApprovalStatus, get_approval_history, record_approval_history
from apps.core.permissions import admin_role_required, role_required, scope_queryset
from apps.masters.forms import ApprovalRemarksForm
from apps.masters.models import School
from apps.membership.forms import MemberEditForm, MemberEntryForm, PublicRegistrationForm
from apps.membership.models import Member, PublicRegistration


def public_register(request):
    form = PublicRegistrationForm(request.POST or None, request.FILES or None)
    if request.method == 'POST' and form.is_valid():
        mobile = form.cleaned_data['mobile_number'].strip()
        if User.objects.filter(mobile_number=mobile).exists():
            form.add_error('mobile_number', 'An account with this mobile number already exists.')
        else:
            with transaction.atomic():
                user = User.objects.create_user(
                    mobile_number=mobile,
                    password=form.cleaned_data['password'],
                    full_name=form.cleaned_data['full_name'],
                    email=form.cleaned_data.get('email', ''),
                    role=UserRole.MEMBER,
                    school=form.cleaned_data['school'],
                    local_association=form.cleaned_data['school'].local_association,
                    district_association=form.cleaned_data['school'].district_association,
                    is_active=False,
                )
                reg = form.save(commit=False)
                reg.user = user
                reg.status = ApprovalStatus.PENDING_SCHOOL
                reg.save()
                record_approval_history(
                    reg, stage='public_submission', action=ApprovalAction.SUBMITTED,
                    from_status='', to_status=ApprovalStatus.PENDING_SCHOOL,
                    user=user, submitted_at=reg.submitted_at,
                )
            messages.success(request, 'Registration submitted! Your School will review your application.')
            return redirect('accounts:login')
    return render(request, 'membership/public_register.html', {'form': form})


@role_required(UserRole.STATE_ADMIN, UserRole.SCHOOL)
def public_registration_queue(request):
    qs = scope_queryset(
        PublicRegistration.objects.select_related('school', 'group', 'user'),
        request.user,
        school_field='school_id',
    )
    status = request.GET.get('status', ApprovalStatus.PENDING_SCHOOL)
    if status:
        qs = qs.filter(status=status)
    paginator = Paginator(qs, 20)
    return render(request, 'membership/public_reg_queue.html', {
        'page_obj': paginator.get_page(request.GET.get('page')),
        'selected_status': status,
    })


@role_required(UserRole.STATE_ADMIN, UserRole.SCHOOL)
def public_registration_review(request, pk):
    qs = scope_queryset(
        PublicRegistration.objects.select_related('school', 'group', 'user'),
        request.user,
        school_field='school_id',
    )
    reg = get_object_or_404(qs, pk=pk)
    can_review = reg.status == ApprovalStatus.PENDING_SCHOOL
    form = ApprovalRemarksForm(request.POST or None)

    if request.method == 'POST':
        if not can_review:
            raise PermissionDenied('This registration has already been reviewed.')
        if form.is_valid():
            action = form.cleaned_data['action']
            remarks = form.cleaned_data['remarks']
            prev = reg.status
            with transaction.atomic():
                reg.reviewed_by = request.user
                reg.review_remarks = remarks
                reg.reviewed_at = timezone.now()
                if action == 'approve':
                    reg.status = ApprovalStatus.APPROVED
                    reg.save()
                    member = Member.objects.create(
                        user=reg.user,
                        public_registration=reg,
                        school=reg.school,
                        local_association=reg.school.local_association,
                        district_association=reg.school.district_association,
                        group=reg.group,
                        full_name=reg.full_name,
                        mobile_number=reg.mobile_number,
                        email=reg.email,
                        date_of_birth=reg.date_of_birth,
                        gender=reg.gender,
                        guardian_name=reg.guardian_name,
                        address=reg.address,
                        photo=reg.photo,
                        id_document=reg.id_document,
                        approval_status=ApprovalStatus.PENDING_LOCAL,
                        is_active=False,
                        submitted_by=request.user,
                    )
                    record_approval_history(
                        reg, stage='school', action=ApprovalAction.APPROVED,
                        from_status=prev, to_status=reg.status, user=request.user,
                        remarks=remarks, submitted_at=reg.submitted_at,
                    )
                    record_approval_history(
                        member, stage='school_intake', action=ApprovalAction.SUBMITTED,
                        from_status='', to_status=ApprovalStatus.PENDING_LOCAL,
                        user=request.user, remarks='Created from approved public registration',
                        submitted_at=member.submitted_at,
                    )
                    messages.success(request, 'Public registration approved and Member sent to Local Association.')
                else:
                    reg.status = ApprovalStatus.REJECTED
                    reg.save()
                    record_approval_history(
                        reg, stage='school', action=ApprovalAction.REJECTED,
                        from_status=prev, to_status=reg.status, user=request.user,
                        remarks=remarks, submitted_at=reg.submitted_at,
                    )
                    messages.warning(request, 'Public registration rejected.')
            return redirect('membership:public_registration_queue')

    return render(request, 'membership/public_reg_review.html', {
        'reg': reg,
        'form': form,
        'can_review': can_review,
        'history': get_approval_history(reg),
    })


@role_required(UserRole.STATE_ADMIN, UserRole.SCHOOL)
def student_entry(request):
    form = MemberEntryForm(request.POST or None, request.FILES or None)
    if request.user.role == UserRole.SCHOOL and request.user.school_id:
        form.fields['school'].queryset = School.objects.filter(pk=request.user.school_id)
    else:
        form.fields['school'].queryset = School.objects.filter(is_active=True)

    if request.method == 'POST' and form.is_valid():
        member = form.save(commit=False)
        if request.user.role == UserRole.SCHOOL:
            member.school = request.user.school
        member.local_association = member.school.local_association
        member.district_association = member.school.district_association
        member.submitted_by = request.user
        member.approval_status = ApprovalStatus.PENDING_LOCAL
        member.is_active = False

        with transaction.atomic():
            user = User.objects.filter(mobile_number=member.mobile_number).first()
            if not user:
                user = User.objects.create_user(
                    mobile_number=member.mobile_number,
                    password=member.mobile_number,
                    full_name=member.full_name,
                    email=member.email,
                    role=UserRole.MEMBER,
                    school=member.school,
                    local_association=member.local_association,
                    district_association=member.district_association,
                    is_active=False,
                )
            member.user = user
            member.save()
            record_approval_history(
                member, stage='school_entry', action=ApprovalAction.SUBMITTED,
                from_status='', to_status=ApprovalStatus.PENDING_LOCAL,
                user=request.user, submitted_at=member.submitted_at,
            )
        messages.success(request, 'Student/Member submitted to Local Association for approval.')
        return redirect('membership:member_list')
    return render(request, 'membership/member_form.html', {'form': form, 'title': 'Student / Member Entry'})


@admin_role_required
def member_list(request):
    q = request.GET.get('q', '').strip()
    status = request.GET.get('status', '').strip()
    qs = scope_queryset(
        Member.objects.select_related('school', 'local_association', 'district_association', 'group'),
        request.user,
        district_field='district_association_id',
        local_field='local_association_id',
        school_field='school_id',
    )
    if q:
        qs = qs.filter(Q(full_name__icontains=q) | Q(mobile_number__icontains=q) | Q(member_code__icontains=q))
    if status:
        qs = qs.filter(approval_status=status)
    paginator = Paginator(qs, 20)
    return render(request, 'membership/member_list.html', {
        'page_obj': paginator.get_page(request.GET.get('page')),
        'q': q,
        'selected_status': status,
        'status_choices': ApprovalStatus.choices,
    })


@admin_role_required
def member_detail(request, pk):
    qs = scope_queryset(
        Member.objects.select_related('school', 'local_association', 'district_association', 'group', 'user'),
        request.user,
        district_field='district_association_id',
        local_field='local_association_id',
        school_field='school_id',
    )
    member = get_object_or_404(qs, pk=pk)
    return render(request, 'membership/member_detail.html', {
        'member': member,
        'history': get_approval_history(member),
    })


@role_required(UserRole.STATE_ADMIN, UserRole.SCHOOL)
def member_edit(request, pk):
    qs = scope_queryset(
        Member.objects.all(),
        request.user,
        school_field='school_id',
    )
    member = get_object_or_404(qs, pk=pk)
    form = MemberEditForm(request.POST or None, request.FILES or None, instance=member)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Member details updated.')
        return redirect('membership:member_detail', pk=member.pk)
    return render(request, 'membership/member_form.html', {'form': form, 'title': f'Edit Member: {member.full_name}'})


@role_required(UserRole.MEMBER)
def member_my_profile(request):
    member = getattr(request.user, 'member_profile', None)
    if not member:
        messages.warning(request, 'No member profile linked to your account.')
        return redirect('accounts:member_dashboard')
    return render(request, 'membership/member_detail.html', {
        'member': member,
        'history': get_approval_history(member),
    })


@role_required(UserRole.STATE_ADMIN, UserRole.DISTRICT_ASSOC, UserRole.LOCAL_ASSOC)
def member_approval_queue(request):
    user = request.user
    qs = scope_queryset(
        Member.objects.select_related('school', 'local_association', 'district_association', 'group'),
        user,
        district_field='district_association_id',
        local_field='local_association_id',
    )
    if user.role == UserRole.LOCAL_ASSOC:
        qs = qs.filter(approval_status=ApprovalStatus.PENDING_LOCAL)
    elif user.role == UserRole.DISTRICT_ASSOC:
        qs = qs.filter(approval_status=ApprovalStatus.PENDING_DISTRICT)
    elif user.is_state_admin:
        qs = qs.filter(approval_status=ApprovalStatus.PENDING_STATE)

    paginator = Paginator(qs, 20)
    return render(request, 'membership/member_approval_queue.html', {
        'page_obj': paginator.get_page(request.GET.get('page')),
    })


@role_required(UserRole.STATE_ADMIN, UserRole.DISTRICT_ASSOC, UserRole.LOCAL_ASSOC)
def member_review(request, pk):
    user = request.user
    qs = scope_queryset(
        Member.objects.select_related('school', 'local_association', 'district_association', 'group', 'user'),
        user,
        district_field='district_association_id',
        local_field='local_association_id',
    )
    member = get_object_or_404(qs, pk=pk)

    can_review = (
        (user.role == UserRole.LOCAL_ASSOC and member.approval_status == ApprovalStatus.PENDING_LOCAL)
        or (user.role == UserRole.DISTRICT_ASSOC and member.approval_status == ApprovalStatus.PENDING_DISTRICT)
        or (user.is_state_admin and member.approval_status == ApprovalStatus.PENDING_STATE)
    )

    form = ApprovalRemarksForm(request.POST or None)
    if request.method == 'POST':
        if not can_review:
            raise PermissionDenied('You cannot approve or reject this member at its current stage.')
        if form.is_valid():
            action = form.cleaned_data['action']
            remarks = form.cleaned_data['remarks']
            prev = member.approval_status

            with transaction.atomic():
                if user.role == UserRole.LOCAL_ASSOC:
                    stage = 'local'
                    if action == 'approve':
                        member.approval_status = ApprovalStatus.PENDING_DISTRICT
                        act_enum = ApprovalAction.APPROVED
                    else:
                        member.approval_status = ApprovalStatus.REJECTED
                        act_enum = ApprovalAction.REJECTED
                elif user.role == UserRole.DISTRICT_ASSOC:
                    stage = 'district'
                    if action == 'approve':
                        member.approval_status = ApprovalStatus.PENDING_STATE
                        act_enum = ApprovalAction.APPROVED
                    else:
                        member.approval_status = ApprovalStatus.REJECTED
                        act_enum = ApprovalAction.REJECTED
                else:
                    stage = 'state'
                    if action == 'approve':
                        member.approval_status = ApprovalStatus.APPROVED
                        member.is_active = True
                        member.approved_at = timezone.now()
                        act_enum = ApprovalAction.APPROVED
                        if member.user:
                            member.user.is_active = True
                            member.user.save(update_fields=['is_active'])
                    else:
                        member.approval_status = ApprovalStatus.REJECTED
                        member.is_active = False
                        act_enum = ApprovalAction.REJECTED

                member.save()
                record_approval_history(
                    member, stage=stage, action=act_enum, from_status=prev,
                    to_status=member.approval_status, user=user, remarks=remarks,
                    submitted_at=member.submitted_at,
                )
            messages.success(request, f'Member {act_enum} at {stage} stage.')
            return redirect('membership:member_approval_queue')

    return render(request, 'membership/member_review.html', {
        'member': member,
        'form': form,
        'can_review': can_review,
        'history': get_approval_history(member),
    })
