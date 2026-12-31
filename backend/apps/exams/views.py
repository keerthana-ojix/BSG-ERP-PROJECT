from decimal import Decimal
from django.contrib import messages
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from apps.accounts.models import UserRole
from apps.core.models import ApprovalAction, ApprovalStatus, get_approval_history, record_approval_history
from apps.core.permissions import admin_role_required, role_required, scope_queryset, state_admin_required
from apps.exams.forms import (
    AchievementForm, BadgeForm, ExamForm, ExamQuestionForm, ExamRequestForm, ExamResultForm,
    MemberAchievementForm, MemberBadgeForm,
)
from apps.exams.models import (
    Achievement, Badge, Exam, ExamAnswer, ExamQuestion, ExamRequest, ExamResult,
    MemberAchievement, MemberBadge, ResultStatus,
)
from apps.masters.forms import ApprovalRemarksForm
from apps.membership.models import Member


@state_admin_required
def exam_master_list(request):
    exam_form = ExamForm(request.POST if request.POST.get('form_type') == 'exam' else None)
    badge_form = BadgeForm(request.POST if request.POST.get('form_type') == 'badge' else None)
    ach_form = AchievementForm(request.POST if request.POST.get('form_type') == 'achievement' else None)

    if request.method == 'POST':
        ft = request.POST.get('form_type')
        if ft == 'exam' and exam_form.is_valid():
            exam_form.save()
            messages.success(request, 'Exam created.')
            return redirect('exams:exam_master_list')
        if ft == 'badge' and badge_form.is_valid():
            badge_form.save()
            messages.success(request, 'Badge created.')
            return redirect('exams:exam_master_list')
        if ft == 'achievement' and ach_form.is_valid():
            ach_form.save()
            messages.success(request, 'Achievement created.')
            return redirect('exams:exam_master_list')

    return render(request, 'exams/master_list.html', {
        'exams': Exam.objects.select_related('subject', 'group').all(),
        'badges': Badge.objects.select_related('group').all(),
        'achievements': Achievement.objects.all(),
        'exam_form': exam_form,
        'badge_form': badge_form,
        'ach_form': ach_form,
    })


def _handle_three_stage_review(request, obj, *, activate_on_approve=False, extra_on_approve=None):
    user = request.user
    can_review = (
        (user.role == UserRole.LOCAL_ASSOC and obj.approval_status == ApprovalStatus.PENDING_LOCAL)
        or (user.role == UserRole.DISTRICT_ASSOC and obj.approval_status == ApprovalStatus.PENDING_DISTRICT)
        or (user.is_state_admin and obj.approval_status == ApprovalStatus.PENDING_STATE)
    )
    form = ApprovalRemarksForm(request.POST or None)
    if request.method == 'POST':
        if not can_review:
            raise PermissionDenied('You are not authorized to review this record at its current stage.')
        if form.is_valid():
            action = form.cleaned_data['action']
            remarks = form.cleaned_data['remarks']
            prev = obj.approval_status
            with transaction.atomic():  # pyrefly: ignore[bad-context-manager]
                if user.role == UserRole.LOCAL_ASSOC:
                    stage = 'local'
                    obj.approval_status = ApprovalStatus.PENDING_DISTRICT if action == 'approve' else ApprovalStatus.REJECTED
                elif user.role == UserRole.DISTRICT_ASSOC:
                    stage = 'district'
                    obj.approval_status = ApprovalStatus.PENDING_STATE if action == 'approve' else ApprovalStatus.REJECTED
                else:
                    stage = 'state'
                    if action == 'approve':
                        obj.approval_status = ApprovalStatus.APPROVED
                        obj.approved_at = timezone.now()
                        if activate_on_approve and hasattr(obj, 'is_active'):
                            obj.is_active = True
                        if extra_on_approve:
                            extra_on_approve(obj, user, remarks)
                    else:
                        obj.approval_status = ApprovalStatus.REJECTED
                        if hasattr(obj, 'is_active'):
                            obj.is_active = False

                act_enum = ApprovalAction.APPROVED if action == 'approve' else ApprovalAction.REJECTED
                obj.save()
                record_approval_history(
                    obj, stage=stage, action=act_enum, from_status=prev,
                    to_status=obj.approval_status, user=user, remarks=remarks,
                    submitted_at=obj.submitted_at,
                )
            messages.success(request, f'Record {act_enum} at {stage} stage.')
            return True, form, can_review
    return False, form, can_review


@admin_role_required
def exam_request_list(request):
    qs = scope_queryset(
        ExamRequest.objects.select_related('exam', 'member__school', 'linked_achievement__achievement'),
        request.user,
        district_field='member__district_association_id',
        local_field='member__local_association_id',
        school_field='member__school_id',
    )
    status = request.GET.get('status', '').strip()
    if status:
        qs = qs.filter(approval_status=status)
    paginator = Paginator(qs, 20)
    return render(request, 'exams/exam_request_list.html', {
        'page_obj': paginator.get_page(request.GET.get('page')),
        'selected_status': status,
        'status_choices': ApprovalStatus.choices,
    })


@admin_role_required
def exam_request_create(request):
    form = ExamRequestForm(request.POST or None)
    form.fields['member'].queryset = scope_queryset(
        Member.objects.filter(is_active=True),
        request.user,
        district_field='district_association_id',
        local_field='local_association_id',
        school_field='school_id',
    )
    if request.method == 'POST' and form.is_valid():
        with transaction.atomic():  # pyrefly: ignore[bad-context-manager]
            req = form.save(commit=False)
            req.submitted_by = request.user
            req.approval_status = ApprovalStatus.PENDING_LOCAL
            ach = form.cleaned_data.get('achievement')
            if ach:
                ma = MemberAchievement.objects.create(
                    member=req.member,
                    achievement=ach,
                    approval_status=ApprovalStatus.PENDING_LOCAL,
                    is_active=False,
                    submitted_by=request.user,
                )
                req.linked_achievement = ma
            req.save()
            record_approval_history(
                req, stage='submission', action=ApprovalAction.SUBMITTED,
                from_status='', to_status=ApprovalStatus.PENDING_LOCAL,
                user=request.user, submitted_at=req.submitted_at,
            )
        messages.success(request, 'Exam request submitted for Local Association approval.')
        return redirect('exams:exam_request_list')
    return render(request, 'masters/generic_form.html', {
        'form': form, 'title': 'Submit Exam Request', 'back_url': 'exams:exam_request_list',
    })


@admin_role_required
def exam_request_review(request, pk):
    qs = scope_queryset(
        ExamRequest.objects.select_related('exam', 'member__school', 'linked_achievement__achievement'),
        request.user,
        district_field='member__district_association_id',
        local_field='member__local_association_id',
        school_field='member__school_id',
    )
    req = get_object_or_404(qs, pk=pk)

    def _activate_ach(obj, user, remarks):
        if obj.linked_achievement:
            ma = obj.linked_achievement
            ma.approval_status = ApprovalStatus.APPROVED
            ma.is_active = True
            ma.approved_at = timezone.now()
            ma.save()
            record_approval_history(
                ma, stage='exam_final_activation', action=ApprovalAction.APPROVED,
                from_status=ApprovalStatus.PENDING_LOCAL, to_status=ApprovalStatus.APPROVED,
                user=user, remarks='Activated via final exam approval',
            )

    done, form, can_review = _handle_three_stage_review(request, req, extra_on_approve=_activate_ach)
    if done:
        return redirect('exams:exam_request_list')

    return render(request, 'exams/exam_request_detail.html', {
        'req': req,
        'form': form,
        'can_review': can_review,
        'history': get_approval_history(req),
    })


@state_admin_required
def exam_result_entry(request, pk):
    qs = scope_queryset(
        ExamRequest.objects.select_related('exam', 'member'),
        request.user,
        district_field='member__district_association_id',
        local_field='member__local_association_id',
        school_field='member__school_id',
    )
    req = get_object_or_404(qs, pk=pk)
    existing = getattr(req, 'result', None)
    form = ExamResultForm(request.POST or None, instance=existing)
    if request.method == 'POST' and form.is_valid():
        res = form.save(commit=False)
        res.exam_request = req
        res.entered_by = request.user
        res.save()
        messages.success(request, 'Exam result saved.')
        return redirect('exams:exam_request_review', pk=req.pk)
    return render(request, 'masters/generic_form.html', {
        'form': form, 'title': f'Exam Result: {req.member.full_name} ({req.exam.name})', 'back_url': 'exams:exam_request_list',
    })


@admin_role_required
def badge_assignment_list(request):
    badges_qs = scope_queryset(
        MemberBadge.objects.select_related('member__school', 'badge'),
        request.user,
        district_field='member__district_association_id',
        local_field='member__local_association_id',
        school_field='member__school_id',
    )
    ach_qs = scope_queryset(
        MemberAchievement.objects.select_related('member__school', 'achievement'),
        request.user,
        district_field='member__district_association_id',
        local_field='member__local_association_id',
        school_field='member__school_id',
    )
    return render(request, 'exams/badge_achievement_list.html', {
        'badges': badges_qs[:50],
        'achievements': ach_qs[:50],
    })


@admin_role_required
def badge_assign(request):
    form = MemberBadgeForm(request.POST or None)
    form.fields['member'].queryset = scope_queryset(
        Member.objects.filter(is_active=True),
        request.user,
        district_field='district_association_id',
        local_field='local_association_id',
        school_field='school_id',
    )
    if request.method == 'POST' and form.is_valid():
        mb = form.save(commit=False)
        mb.submitted_by = request.user
        mb.approval_status = ApprovalStatus.PENDING_LOCAL
        mb.is_active = False
        mb.save()
        record_approval_history(
            mb, stage='submission', action=ApprovalAction.SUBMITTED,
            from_status='', to_status=ApprovalStatus.PENDING_LOCAL,
            user=request.user, submitted_at=mb.submitted_at,
        )
        messages.success(request, 'Badge assigned and submitted for approval.')
        return redirect('exams:badge_assignment_list')
    return render(request, 'masters/generic_form.html', {
        'form': form, 'title': 'Assign Badge to Member', 'back_url': 'exams:badge_assignment_list',
    })


@admin_role_required
def achievement_assign(request):
    form = MemberAchievementForm(request.POST or None)
    form.fields['member'].queryset = scope_queryset(
        Member.objects.filter(is_active=True),
        request.user,
        district_field='district_association_id',
        local_field='local_association_id',
        school_field='school_id',
    )
    if request.method == 'POST' and form.is_valid():
        ma = form.save(commit=False)
        ma.submitted_by = request.user
        ma.approval_status = ApprovalStatus.PENDING_LOCAL
        ma.is_active = False
        ma.save()
        record_approval_history(
            ma, stage='submission', action=ApprovalAction.SUBMITTED,
            from_status='', to_status=ApprovalStatus.PENDING_LOCAL,
            user=request.user, submitted_at=ma.submitted_at,
        )
        messages.success(request, 'Achievement assigned and submitted for approval.')
        return redirect('exams:badge_assignment_list')
    return render(request, 'masters/generic_form.html', {
        'form': form, 'title': 'Assign Achievement to Member', 'back_url': 'exams:badge_assignment_list',
    })


@role_required(UserRole.STATE_ADMIN, UserRole.DISTRICT_ASSOC, UserRole.LOCAL_ASSOC)
def badge_review(request, pk):
    qs = scope_queryset(
        MemberBadge.objects.select_related('member__school', 'badge'),
        request.user,
        district_field='member__district_association_id',
        local_field='member__local_association_id',
    )
    mb = get_object_or_404(qs, pk=pk)
    done, form, can_review = _handle_three_stage_review(request, mb, activate_on_approve=True)
    if done:
        return redirect('exams:badge_assignment_list')
    return render(request, 'exams/badge_review.html', {
        'item': mb,
        'item_label': f'Badge: {mb.badge.name}',
        'form': form,
        'can_review': can_review,
        'history': get_approval_history(mb),
    })


@role_required(UserRole.STATE_ADMIN, UserRole.DISTRICT_ASSOC, UserRole.LOCAL_ASSOC)
def achievement_review(request, pk):
    qs = scope_queryset(
        MemberAchievement.objects.select_related('member__school', 'achievement'),
        request.user,
        district_field='member__district_association_id',
        local_field='member__local_association_id',
    )
    ma = get_object_or_404(qs, pk=pk)
    done, form, can_review = _handle_three_stage_review(request, ma, activate_on_approve=True)
    if done:
        return redirect('exams:badge_assignment_list')
    return render(request, 'exams/badge_review.html', {
        'item': ma,
        'item_label': f'Achievement: {ma.achievement.name}',
        'form': form,
        'can_review': can_review,
        'history': get_approval_history(ma),
    })


@state_admin_required
def exam_questions(request, pk):
    exam = get_object_or_404(Exam, pk=pk)
    form = ExamQuestionForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        q = form.save(commit=False)
        q.exam = exam
        q.save()
        messages.success(request, 'Question added to exam.')
        return redirect('exams:exam_questions', pk=exam.pk)
    questions = exam.questions.all()
    return render(request, 'exams/question_list.html', {
        'exam': exam,
        'questions': questions,
        'form': form,
    })


@state_admin_required
@require_POST
def exam_question_delete(request, pk):
    q = get_object_or_404(ExamQuestion, pk=pk)
    exam_pk = q.exam_id
    q.delete()
    messages.success(request, 'Question deleted.')
    return redirect('exams:exam_questions', pk=exam_pk)


@role_required(UserRole.MEMBER)
def my_exams(request):
    member = getattr(request.user, 'member_profile', None)
    if not member:
        messages.warning(request, 'No active member profile linked to your account.')
        return redirect('accounts:member_dashboard')
    requests_qs = ExamRequest.objects.filter(
        member=member, approval_status=ApprovalStatus.APPROVED
    ).select_related('exam', 'linked_achievement__achievement')
    return render(request, 'exams/my_exams.html', {
        'exam_requests': requests_qs,
    })


@role_required(UserRole.MEMBER)
def take_online_exam(request, pk):
    member = getattr(request.user, 'member_profile', None)
    if not member:
        raise PermissionDenied('Member profile required.')
    exam_req = get_object_or_404(
        ExamRequest.objects.select_related('exam', 'member'),
        pk=pk,
        member=member,
        approval_status=ApprovalStatus.APPROVED,
    )
    existing_result = ExamResult.objects.filter(exam_request=exam_req).first()
    if existing_result:
        messages.info(request, 'You have already completed this exam.')
        return redirect('exams:my_exams')

    questions = list(exam_req.exam.questions.all())
    if not questions:
        messages.warning(request, 'No questions have been added to this exam yet. Please contact State Admin.')
        return redirect('exams:my_exams')

    if request.method == 'POST':
        total_marks = Decimal('0')
        max_possible = sum((q.marks for q in questions), Decimal('0'))
        with transaction.atomic():  # pyrefly: ignore[bad-context-manager]
            for q in questions:
                selected = request.POST.get(f'question_{q.pk}', '').strip().upper()
                if selected not in ('A', 'B', 'C', 'D'):
                    selected = 'A'
                is_correct = selected == q.correct_option
                awarded = q.marks if is_correct else Decimal('0')
                total_marks += awarded
                ExamAnswer.objects.update_or_create(
                    exam_request=exam_req,
                    question=q,
                    defaults={
                        'selected_option': selected,
                        'is_correct': is_correct,
                        'marks_awarded': awarded,
                    },
                )
            passed = total_marks >= exam_req.exam.pass_marks
            pct = (total_marks / max_possible * Decimal('100')) if max_possible > 0 else Decimal('0')
            grade = 'A' if pct >= 75 else ('B' if pct >= 60 else ('C' if passed else 'F'))
            ExamResult.objects.create(
                exam_request=exam_req,
                marks_obtained=total_marks,
                grade=grade,
                result_status=ResultStatus.PASS if passed else ResultStatus.FAIL,
                remarks='Auto-graded from online exam submission',
                entered_by=request.user,
            )
        messages.success(request, f'Exam submitted! Your score: {total_marks} ({grade}).')
        return redirect('exams:my_exams')

    return render(request, 'exams/take_exam.html', {
        'exam_req': exam_req,
        'questions': questions,
    })
