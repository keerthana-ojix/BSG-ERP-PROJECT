import json
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db.models import ProtectedError, Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from apps.accounts.models import UserRole
from apps.core.models import ApprovalAction, ApprovalStatus, get_approval_history, record_approval_history
from apps.core.permissions import admin_role_required, role_required, scope_queryset, state_admin_required
from apps.masters.forms import (
    ApprovalRemarksForm, CityForm, DesignationForm, DistrictAssociationForm,
    DistrictForm, EducationTypeForm, GroupForm, KARNATAKA_DISTRICT_CODES, LocalAssociationForm,
    SchoolForm, StateForm, SubjectForm, UnitLeaderForm,
)
from apps.masters.models import (
    City, Designation, District, DistrictAssociation, EducationType,
    Group, LocalAssociation, School, State, Subject, UnitLeader,
)
from apps.membership.models import Member


@state_admin_required
def state_list(request):
    state_form = StateForm(request.POST if request.POST.get('form_type') == 'state' else None)
    district_form = DistrictForm(request.POST if request.POST.get('form_type') == 'district' else None)
    city_form = CityForm(request.POST if request.POST.get('form_type') == 'city' else None)

    if request.method == 'POST':
        ft = request.POST.get('form_type')
        if ft == 'state' and state_form.is_valid():
            state_form.save()
            messages.success(request, 'State saved.')
            return redirect('masters:state_list')
        if ft == 'district' and district_form.is_valid():
            district_form.save()
            messages.success(request, 'District saved.')
            return redirect('masters:state_list')
        if ft == 'city' and city_form.is_valid():
            city_form.save()
            messages.success(request, 'City saved.')
            return redirect('masters:state_list')

    return render(request, 'masters/geo_list.html', {
        'states': State.objects.all(),
        'districts': District.objects.select_related('state').all(),
        'cities': City.objects.select_related('district__state').all(),
        'state_form': state_form,
        'district_form': district_form,
        'city_form': city_form,
    })


@state_admin_required
@require_POST
def district_delete(request, pk):
    dist = get_object_or_404(District, pk=pk)
    try:
        dist.delete()
        messages.success(request, f'District "{dist.name}" deleted.')
    except ProtectedError:
        messages.error(request, f'Cannot delete "{dist.name}" because it is linked to existing associations or schools.')
    return redirect('masters:state_list')


@state_admin_required
def lookup_masters(request):
    edu_form = EducationTypeForm(request.POST if request.POST.get('form_type') == 'edu' else None)
    desig_form = DesignationForm(request.POST if request.POST.get('form_type') == 'desig' else None)
    group_form = GroupForm(request.POST if request.POST.get('form_type') == 'group' else None)
    subject_form = SubjectForm(request.POST if request.POST.get('form_type') == 'subject' else None)

    if request.method == 'POST':
        ft = request.POST.get('form_type')
        if ft == 'edu' and edu_form.is_valid():
            edu_form.save()
            messages.success(request, 'Education Type added.')
            return redirect('masters:lookup_masters')
        if ft == 'desig' and desig_form.is_valid():
            desig_form.save()
            messages.success(request, 'Designation added.')
            return redirect('masters:lookup_masters')
        if ft == 'group' and group_form.is_valid():
            group_form.save()
            messages.success(request, 'Group added.')
            return redirect('masters:lookup_masters')
        if ft == 'subject' and subject_form.is_valid():
            subject_form.save()
            messages.success(request, 'Subject added.')
            return redirect('masters:lookup_masters')

    return render(request, 'masters/lookup_masters.html', {
        'education_types': EducationType.objects.all(),
        'designations': Designation.objects.all(),
        'groups': Group.objects.all(),
        'subjects': Subject.objects.all(),
        'edu_form': edu_form,
        'desig_form': desig_form,
        'group_form': group_form,
        'subject_form': subject_form,
    })


@state_admin_required
def district_assoc_list(request):
    q = request.GET.get('q', '').strip()
    qs = DistrictAssociation.objects.select_related('district__state').all()
    if q:
        qs = qs.filter(Q(name__icontains=q) | Q(code__icontains=q))
    paginator = Paginator(qs, 20)
    return render(request, 'masters/district_assoc_list.html', {
        'page_obj': paginator.get_page(request.GET.get('page')),
        'q': q,
    })


@state_admin_required
def district_assoc_create(request):
    form = DistrictAssociationForm(request.POST or None)
    district_codes = {
        str(d.pk): KARNATAKA_DISTRICT_CODES.get(d.name, f'KA-{d.name[:3].upper()}-DA')
        for d in District.objects.all()
    }
    if request.method == 'POST' and form.is_valid():
        obj = form.save(commit=False)
        if not obj.code and obj.district_id:
            obj.code = district_codes.get(str(obj.district_id), '')
        obj.save()
        messages.success(request, 'District Association created.')
        return redirect('masters:district_assoc_list')
    return render(request, 'masters/generic_form.html', {
        'form': form,
        'title': 'Add District Association',
        'back_url': 'masters:district_assoc_list',
        'district_codes_json': json.dumps(district_codes),
    })


@state_admin_required
@require_POST
def district_assoc_delete(request, pk):
    da = get_object_or_404(DistrictAssociation, pk=pk)
    try:
        da.delete()
        messages.success(request, f'District Association "{da.name}" deleted.')
    except ProtectedError:
        messages.error(request, f'Cannot delete "{da.name}" because it is linked to existing local associations or schools.')
    return redirect('masters:district_assoc_list')


@role_required(UserRole.STATE_ADMIN, UserRole.DISTRICT_ASSOC)
def local_assoc_list(request):
    q = request.GET.get('q', '').strip()
    qs = scope_queryset(
        LocalAssociation.objects.select_related('district_association').all(),
        request.user,
        district_field='district_association_id',
    )
    if q:
        qs = qs.filter(Q(name__icontains=q) | Q(code__icontains=q))
    paginator = Paginator(qs, 20)
    return render(request, 'masters/local_assoc_list.html', {
        'page_obj': paginator.get_page(request.GET.get('page')),
        'q': q,
    })


@state_admin_required
def local_assoc_edit(request, pk):
    obj = get_object_or_404(LocalAssociation, pk=pk)
    form = LocalAssociationForm(request.POST or None, instance=obj)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Local Association updated.')
        return redirect('masters:local_assoc_list')
    return render(request, 'masters/generic_form.html', {
        'form': form, 'title': f'Edit Local Association: {obj.name}', 'back_url': 'masters:local_assoc_list',
    })


@state_admin_required
@require_POST
def local_assoc_delete(request, pk):
    obj = get_object_or_404(LocalAssociation, pk=pk)
    try:
        obj.delete()
        messages.success(request, f'Local Association "{obj.name}" deleted.')
    except ProtectedError:
        messages.error(request, f'Cannot delete "{obj.name}" because it is linked to existing schools or members.')
    return redirect('masters:local_assoc_list')


@state_admin_required
def local_assoc_create(request):
    form = LocalAssociationForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        obj = form.save(commit=False)
        obj.created_by = request.user
        obj.approval_status = ApprovalStatus.PENDING_STATE
        obj.is_active = False
        obj.save()
        record_approval_history(
            obj, stage='submission', action=ApprovalAction.SUBMITTED,
            from_status='', to_status=ApprovalStatus.PENDING_STATE,
            user=request.user, submitted_at=obj.submitted_at,
        )
        messages.success(request, 'Local Association submitted for State approval.')
        return redirect('masters:local_assoc_list')
    return render(request, 'masters/generic_form.html', {'form': form, 'title': 'Add Local Association', 'back_url': 'masters:local_assoc_list'})


@state_admin_required
def local_assoc_review(request, pk):
    obj = get_object_or_404(LocalAssociation, pk=pk)
    form = ApprovalRemarksForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        if obj.approval_status != ApprovalStatus.PENDING_STATE:
            messages.error(request, 'This Local Association is not pending State review.')
            return redirect('masters:local_assoc_list')
        action = form.cleaned_data['action']
        remarks = form.cleaned_data['remarks']
        prev = obj.approval_status
        if action == 'approve':
            obj.approval_status = ApprovalStatus.APPROVED
            obj.is_active = True
            obj.approved_at = timezone.now()
            act_enum = ApprovalAction.APPROVED
        else:
            obj.approval_status = ApprovalStatus.REJECTED
            obj.is_active = False
            act_enum = ApprovalAction.REJECTED
        obj.save()
        record_approval_history(
            obj, stage='state', action=act_enum, from_status=prev,
            to_status=obj.approval_status, user=request.user, remarks=remarks, submitted_at=obj.submitted_at,
        )
        messages.success(request, f'Local Association {act_enum}.')
        return redirect('masters:local_assoc_list')
    return render(request, 'masters/approval_detail.html', {
        'obj': obj,
        'title': f'Local Association Review: {obj.name}',
        'form': form,
        'history': get_approval_history(obj),
        'can_review': obj.approval_status == ApprovalStatus.PENDING_STATE,
        'back_url': 'masters:local_assoc_list',
    })


@admin_role_required
def school_list(request):
    q = request.GET.get('q', '').strip()
    status = request.GET.get('status', '').strip()
    qs = scope_queryset(
        School.objects.select_related('local_association', 'district_association', 'city', 'education_type'),
        request.user,
        district_field='district_association_id',
        local_field='local_association_id',
        school_field='pk',
    )
    if q:
        qs = qs.filter(Q(name__icontains=q) | Q(code__icontains=q))
    if status:
        qs = qs.filter(approval_status=status)
    paginator = Paginator(qs, 20)
    return render(request, 'masters/school_list.html', {
        'page_obj': paginator.get_page(request.GET.get('page')),
        'q': q,
        'selected_status': status,
        'status_choices': ApprovalStatus.choices,
    })


@role_required(UserRole.STATE_ADMIN, UserRole.LOCAL_ASSOC)
def school_create(request):
    form = SchoolForm(request.POST or None)
    if request.user.role == UserRole.LOCAL_ASSOC and request.user.local_association_id:
        form.fields['local_association'].queryset = LocalAssociation.objects.filter(pk=request.user.local_association_id)
        form.fields['district_association'].queryset = DistrictAssociation.objects.filter(
            pk=request.user.local_association.district_association_id
        )
    if request.method == 'POST' and form.is_valid():
        school = form.save(commit=False)
        if request.user.role == UserRole.LOCAL_ASSOC:
            school.local_association = request.user.local_association
            school.district_association = request.user.local_association.district_association
        school.created_by = request.user
        school.approval_status = ApprovalStatus.PENDING_DISTRICT
        school.is_active = False
        school.save()
        record_approval_history(
            school, stage='local_submission', action=ApprovalAction.SUBMITTED,
            from_status='', to_status=ApprovalStatus.PENDING_DISTRICT,
            user=request.user, submitted_at=school.submitted_at,
        )
        messages.success(request, 'School submitted for District Association review.')
        return redirect('masters:school_list')
    return render(request, 'masters/generic_form.html', {'form': form, 'title': 'Submit School / College', 'back_url': 'masters:school_list'})


@admin_role_required
def school_review(request, pk):
    qs = scope_queryset(
        School.objects.select_related('local_association', 'district_association', 'city', 'education_type'),
        request.user,
        district_field='district_association_id',
        local_field='local_association_id',
        school_field='pk',
    )
    school = get_object_or_404(qs, pk=pk)

    can_review = (
        (request.user.role == UserRole.DISTRICT_ASSOC and school.approval_status == ApprovalStatus.PENDING_DISTRICT)
        or (request.user.is_state_admin and school.approval_status == ApprovalStatus.PENDING_STATE)
    )

    form = ApprovalRemarksForm(request.POST or None)
    if request.method == 'POST':
        if not can_review:
            raise PermissionDenied('You are not authorized to review this school at its current stage.')
        if form.is_valid():
            action = form.cleaned_data['action']
            remarks = form.cleaned_data['remarks']
            prev = school.approval_status
            if request.user.role == UserRole.DISTRICT_ASSOC:
                stage = 'district'
                if action == 'approve':
                    school.approval_status = ApprovalStatus.PENDING_STATE
                    act_enum = ApprovalAction.APPROVED
                else:
                    school.approval_status = ApprovalStatus.REJECTED
                    act_enum = ApprovalAction.REJECTED
            else:
                stage = 'state'
                if action == 'approve':
                    school.approval_status = ApprovalStatus.APPROVED
                    school.is_active = True
                    school.approved_at = timezone.now()
                    act_enum = ApprovalAction.APPROVED
                else:
                    school.approval_status = ApprovalStatus.REJECTED
                    school.is_active = False
                    act_enum = ApprovalAction.REJECTED
            school.save()
            record_approval_history(
                school, stage=stage, action=act_enum, from_status=prev,
                to_status=school.approval_status, user=request.user, remarks=remarks, submitted_at=school.submitted_at,
            )
            messages.success(request, f'School {act_enum} at {stage} stage.')
            return redirect('masters:school_list')

    return render(request, 'masters/approval_detail.html', {
        'obj': school,
        'title': f'School Details & Approval: {school.name}',
        'form': form,
        'history': get_approval_history(school),
        'can_review': can_review,
        'back_url': 'masters:school_list',
    })


@role_required(UserRole.STATE_ADMIN, UserRole.LOCAL_ASSOC)
def school_edit(request, pk):
    qs = scope_queryset(School.objects.all(), request.user, local_field='local_association_id')
    school = get_object_or_404(qs, pk=pk)
    form = SchoolForm(request.POST or None, instance=school)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'School updated.')
        return redirect('masters:school_list')
    return render(request, 'masters/generic_form.html', {
        'form': form, 'title': f'Edit School: {school.name}', 'back_url': 'masters:school_list',
    })


@state_admin_required
@require_POST
def school_delete(request, pk):
    school = get_object_or_404(School, pk=pk)
    try:
        school.delete()
        messages.success(request, f'School "{school.name}" deleted.')
    except ProtectedError:
        messages.error(request, f'Cannot delete "{school.name}" because it has linked members or records.')
    return redirect('masters:school_list')


@admin_role_required
def unit_leader_list(request):
    q = request.GET.get('q', '').strip()
    qs = scope_queryset(
        UnitLeader.objects.select_related('school', 'designation'),
        request.user,
        district_field='school__district_association_id',
        local_field='school__local_association_id',
        school_field='school_id',
    )
    if q:
        qs = qs.filter(Q(full_name__icontains=q) | Q(mobile_number__icontains=q))
    paginator = Paginator(qs, 20)
    return render(request, 'masters/unit_leader_list.html', {
        'page_obj': paginator.get_page(request.GET.get('page')),
        'q': q,
    })


@role_required(UserRole.STATE_ADMIN, UserRole.SCHOOL)
def unit_leader_create(request):
    form = UnitLeaderForm(request.POST or None, request.FILES or None)
    if request.user.role == UserRole.SCHOOL and request.user.school_id:
        form.fields['school'].queryset = School.objects.filter(pk=request.user.school_id)
    if request.method == 'POST' and form.is_valid():
        ul = form.save(commit=False)
        if request.user.role == UserRole.SCHOOL:
            ul.school = request.user.school
        ul.save()
        messages.success(request, 'Unit Leader added successfully.')
        return redirect('masters:unit_leader_list')
    return render(request, 'masters/generic_form.html', {'form': form, 'title': 'Add Unit Leader', 'back_url': 'masters:unit_leader_list', 'is_multipart': True})


@role_required(UserRole.STATE_ADMIN, UserRole.SCHOOL)
def unit_leader_edit(request, pk):
    qs = scope_queryset(UnitLeader.objects.all(), request.user, school_field='school_id')
    ul = get_object_or_404(qs, pk=pk)
    form = UnitLeaderForm(request.POST or None, request.FILES or None, instance=ul)
    if request.user.role == UserRole.SCHOOL and request.user.school_id:
        form.fields['school'].queryset = School.objects.filter(pk=request.user.school_id)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Unit Leader updated.')
        return redirect('masters:unit_leader_list')
    return render(request, 'masters/generic_form.html', {
        'form': form, 'title': f'Edit Unit Leader: {ul.full_name}', 'back_url': 'masters:unit_leader_list', 'is_multipart': True,
    })


@role_required(UserRole.STATE_ADMIN, UserRole.SCHOOL)
@require_POST
def unit_leader_delete(request, pk):
    qs = scope_queryset(UnitLeader.objects.all(), request.user, school_field='school_id')
    ul = get_object_or_404(qs, pk=pk)
    ul.delete()
    messages.success(request, f'Unit Leader "{ul.full_name}" deleted.')
    return redirect('masters:unit_leader_list')


def ajax_districts(request):
    state_id = request.GET.get('state_id')
    qs = District.objects.filter(state_id=state_id, is_active=True) if state_id else District.objects.none()
    return JsonResponse({'results': [{'id': str(d.id), 'name': d.name} for d in qs]})


def ajax_cities(request):
    district_id = request.GET.get('district_id')
    qs = City.objects.filter(district_id=district_id, is_active=True) if district_id else City.objects.none()
    return JsonResponse({'results': [{'id': str(c.id), 'name': c.name} for c in qs]})


def ajax_district_assocs(request):
    district_id = request.GET.get('district_id')
    qs = DistrictAssociation.objects.filter(district_id=district_id, is_active=True) if district_id else DistrictAssociation.objects.none()
    return JsonResponse({'results': [{'id': str(a.id), 'name': a.name} for a in qs]})


def ajax_local_assocs(request):
    da_id = request.GET.get('district_association_id')
    qs = LocalAssociation.objects.filter(district_association_id=da_id, is_active=True) if da_id else LocalAssociation.objects.none()
    return JsonResponse({'results': [{'id': str(l.id), 'name': l.name} for l in qs]})


def ajax_schools(request):
    la_id = request.GET.get('local_association_id')
    qs = School.objects.filter(local_association_id=la_id, is_active=True) if la_id else School.objects.none()
    return JsonResponse({'results': [{'id': str(s.id), 'name': s.name} for s in qs]})


@login_required
def ajax_unit_leaders(request):
    school_id = request.GET.get('school_id')
    qs = scope_queryset(
        UnitLeader.objects.filter(school_id=school_id, is_active=True),
        request.user,
        district_field='school__district_association_id',
        local_field='school__local_association_id',
        school_field='school_id',
    ) if school_id else UnitLeader.objects.none()
    return JsonResponse({'results': [{'id': str(u.id), 'name': u.full_name} for u in qs]})


@login_required
def ajax_members(request):
    school_id = request.GET.get('school_id')
    qs = scope_queryset(
        Member.objects.filter(school_id=school_id, is_active=True),
        request.user,
        district_field='district_association_id',
        local_field='local_association_id',
        school_field='school_id',
    ) if school_id else Member.objects.none()
    return JsonResponse({'results': [{'id': str(m.id), 'name': m.full_name} for m in qs]})
