from io import BytesIO

import openpyxl
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db.models import Q
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, render
from django.utils import timezone
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas
from reportlab.platypus import Table, TableStyle

from apps.accounts.models import UserRole
from apps.core.models import ApprovalStatus
from apps.core.permissions import admin_role_required, role_required, scope_queryset, state_admin_required
from apps.events.models import Certificate, EventAttendance
from apps.exams.models import ExamRequest, ExamResult, MemberAchievement, MemberBadge, ResultStatus
from apps.masters.models import Designation, DistrictAssociation, Group, LocalAssociation, School, UnitLeader
from apps.membership.models import Member
from apps.reports.forms import ExcelImportForm


@admin_role_required
def report_hub(request):
    user = request.user
    district_id = request.GET.get('district_association', '').strip()
    local_id = request.GET.get('local_association', '').strip()
    school_id = request.GET.get('school', '').strip()
    student_id = request.GET.get('student_id', '').strip()
    report_type = request.GET.get('report_type', 'members')

    members_qs = scope_queryset(
        Member.objects.select_related('school', 'local_association', 'district_association', 'group'),
        user,
        district_field='district_association_id',
        local_field='local_association_id',
        school_field='school_id',
    )
    schools_qs = scope_queryset(
        School.objects.select_related('local_association', 'district_association', 'city'),
        user,
        district_field='district_association_id',
        local_field='local_association_id',
        school_field='pk',
    )
    leaders_qs = scope_queryset(
        UnitLeader.objects.select_related('school', 'designation'),
        user,
        district_field='school__district_association_id',
        local_field='school__local_association_id',
        school_field='school_id',
    )
    results_qs = scope_queryset(
        ExamResult.objects.select_related('exam_request__exam', 'exam_request__member__school'),
        user,
        district_field='exam_request__member__district_association_id',
        local_field='exam_request__member__local_association_id',
        school_field='exam_request__member__school_id',
    )

    if district_id:
        members_qs = members_qs.filter(district_association_id=district_id)
        schools_qs = schools_qs.filter(district_association_id=district_id)
        leaders_qs = leaders_qs.filter(school__district_association_id=district_id)
        results_qs = results_qs.filter(exam_request__member__district_association_id=district_id)
    if local_id:
        members_qs = members_qs.filter(local_association_id=local_id)
        schools_qs = schools_qs.filter(local_association_id=local_id)
        leaders_qs = leaders_qs.filter(school__local_association_id=local_id)
        results_qs = results_qs.filter(exam_request__member__local_association_id=local_id)
    if school_id:
        members_qs = members_qs.filter(school_id=school_id)
        schools_qs = schools_qs.filter(pk=school_id)
        leaders_qs = leaders_qs.filter(school_id=school_id)
        results_qs = results_qs.filter(exam_request__member__school_id=school_id)
    if student_id:
        is_oid = len(student_id) == 24 and all(c in '0123456789abcdefABCDEF' for c in student_id)
        if is_oid:
            members_qs = members_qs.filter(pk=student_id)
            results_qs = results_qs.filter(exam_request__member_id=student_id)
        else:
            members_qs = members_qs.filter(
                Q(member_code__iexact=student_id) | Q(mobile_number__icontains=student_id) | Q(full_name__icontains=student_id)
            )
            results_qs = results_qs.filter(
                Q(exam_request__member__member_code__iexact=student_id)
                | Q(exam_request__member__mobile_number__icontains=student_id)
                | Q(exam_request__member__full_name__icontains=student_id)
            )

    return render(request, 'reports/report_hub.html', {
        'report_type': report_type,
        'members': members_qs[:100],
        'schools': schools_qs[:100],
        'leaders': leaders_qs[:100],
        'results': results_qs[:100],
        'district_assocs': DistrictAssociation.objects.filter(is_active=True),
        'local_assocs': LocalAssociation.objects.filter(is_active=True),
        'all_schools': schools_qs,
        'selected_district': district_id,
        'selected_local': local_id,
        'selected_school': school_id,
        'student_id': student_id,
    })


@state_admin_required
def excel_import(request):
    form = ExcelImportForm(request.POST or None, request.FILES or None)
    summary = None
    if request.method == 'POST' and form.is_valid():
        import_type = form.cleaned_data['import_type']
        wb = openpyxl.load_workbook(form.cleaned_data['file'], data_only=True)
        ws = wb.active
        rows = list(ws.iter_rows(min_row=2, values_only=True))
        created_count = 0
        errors = []

        for idx, row in enumerate(rows, start=2):
            if not any(row):
                continue
            try:
                if import_type == 'school':
                    name, local_id, district_id, phone = (row + (None, None, None, None))[:4]
                    la = LocalAssociation.objects.get(pk=str(local_id).strip())
                    da = DistrictAssociation.objects.get(pk=str(district_id).strip())
                    School.objects.create(
                        name=str(name).strip(),
                        local_association=la,
                        district_association=da,
                        phone=str(phone or ''),
                        approval_status=ApprovalStatus.APPROVED,
                        is_active=True,
                        created_by=request.user,
                        approved_at=timezone.now(),
                    )
                    created_count += 1
                elif import_type == 'unit_leader':
                    school_id, desig_id, full_name, mobile = (row + (None, None, None, None))[:4]
                    school = School.objects.get(pk=str(school_id).strip())
                    desig = Designation.objects.get(pk=str(desig_id).strip())
                    UnitLeader.objects.create(
                        school=school,
                        designation=desig,
                        full_name=str(full_name).strip(),
                        mobile_number=str(mobile).strip(),
                    )
                    created_count += 1
                elif import_type == 'member':
                    school_id, full_name, mobile, group_id = (row + (None, None, None, None))[:4]
                    school = School.objects.get(pk=str(school_id).strip())
                    group = Group.objects.filter(pk=str(group_id).strip()).first() if group_id else None
                    Member.objects.create(
                        school=school,
                        local_association=school.local_association,
                        district_association=school.district_association,
                        group=group,
                        full_name=str(full_name).strip(),
                        mobile_number=str(mobile).strip(),
                        is_existing_member=True,
                        approval_status=ApprovalStatus.PENDING_LOCAL,
                        is_active=False,
                        submitted_by=request.user,
                    )
                    created_count += 1
                elif import_type == 'exam_result':
                    req_id, marks, grade, status = (row + (None, None, None, None))[:4]
                    req = ExamRequest.objects.get(pk=str(req_id).strip())
                    ExamResult.objects.update_or_create(
                        exam_request=req,
                        defaults={
                            'marks_obtained': float(marks),
                            'grade': str(grade or ''),
                            'result_status': str(status or ResultStatus.PASS).lower(),
                            'entered_by': request.user,
                        },
                    )
                    created_count += 1
            except Exception as exc:
                errors.append(f'Row {idx}: {exc}')

        summary = {'created_count': created_count, 'errors': errors}
        messages.success(request, f'Import processed: {created_count} record(s) saved, {len(errors)} error(s).')

    return render(request, 'reports/excel_import.html', {'form': form, 'summary': summary})


@login_required
def print_member_details(request, pk):
    qs = scope_queryset(
        Member.objects.select_related('school', 'local_association', 'district_association', 'group'),
        request.user,
        district_field='district_association_id',
        local_field='local_association_id',
        school_field='school_id',
        member_field='pk',
    )
    member = get_object_or_404(qs, pk=pk)
    badges = MemberBadge.objects.filter(member=member, is_active=True).select_related('badge')
    achievements = MemberAchievement.objects.filter(member=member, is_active=True).select_related('achievement')
    results = ExamResult.objects.filter(exam_request__member=member).select_related('exam_request__exam')
    return render(request, 'reports/print_member_details.html', {
        'member': member,
        'badges': badges,
        'achievements': achievements,
        'results': results,
    })


def _render_progress_card_pdf(member):
    buffer = BytesIO()
    p = canvas.Canvas(buffer, pagesize=A4)
    width, height = A4

    # Header banner
    p.setFillColor(colors.HexColor('#0F2942'))
    p.rect(0, height - 34 * mm, width, 34 * mm, fill=1, stroke=0)
    p.setFillColor(colors.HexColor('#0D9488'))
    p.rect(0, height - 36 * mm, width, 2 * mm, fill=1, stroke=0)

    p.setFillColor(colors.white)
    p.setFont('Helvetica-Bold', 16)
    p.drawString(18 * mm, height - 15 * mm, 'BHARAT SCOUTS AND GUIDES, KARNATAKA')
    p.setFont('Helvetica', 11)
    p.drawString(18 * mm, height - 23 * mm, 'OFFICIAL MEMBER PROGRESS CARD')
    p.setFont('Helvetica', 9)
    p.drawRightString(width - 18 * mm, height - 23 * mm, f'Generated: {timezone.now().strftime("%d %b %Y")}')

    y = height - 46 * mm
    p.setFillColor(colors.HexColor('#1E293B'))
    p.setFont('Helvetica-Bold', 11)
    p.drawString(18 * mm, y, 'Member Details')
    y -= 4 * mm

    info_data = [
        ['Member Name', member.full_name, 'Mobile', member.mobile_number],
        ['Group', member.group.name if member.group else 'N/A', 'Status', member.get_approval_status_display()],
        ['School / College', member.school.name, 'Local Assoc', member.local_association.name],
        ['District Assoc', member.district_association.name, 'Member Code', member.member_code or 'N/A'],
    ]
    info_table = Table(info_data, colWidths=[30 * mm, 62 * mm, 28 * mm, 54 * mm])
    info_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (0, -1), colors.HexColor('#F1F5F9')),
        ('BACKGROUND', (2, 0), (2, -1), colors.HexColor('#F1F5F9')),
        ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
        ('FONTNAME', (2, 0), (2, -1), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 8.5),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#CBD5E1')),
        ('PADDING', (0, 0), (-1, -1), 5),
    ]))
    tw, th = info_table.wrapOn(p, width, height)
    info_table.drawOn(p, 18 * mm, y - th)
    y = y - th - 10 * mm

    # Exam Results Table
    p.setFont('Helvetica-Bold', 11)
    p.drawString(18 * mm, y, 'Exam Performance')
    y -= 4 * mm
    results = ExamResult.objects.filter(exam_request__member=member).select_related('exam_request__exam')
    res_data = [['Exam Name', 'Marks', 'Max Marks', 'Grade', 'Result']]
    if results:
        for r in results:
            res_data.append([
                r.exam_request.exam.name,
                str(r.marks_obtained),
                str(r.exam_request.exam.max_marks),
                r.grade or '-',
                r.get_result_status_display(),
            ])
    else:
        res_data.append(['No exam results recorded yet.', '-', '-', '-', '-'])

    res_table = Table(res_data, colWidths=[72 * mm, 25 * mm, 27 * mm, 22 * mm, 28 * mm])
    res_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#0F2942')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 8.5),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#CBD5E1')),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#F8FAFC')]),
        ('PADDING', (0, 0), (-1, -1), 5),
    ]))
    rw, rh = res_table.wrapOn(p, width, height)
    res_table.drawOn(p, 18 * mm, y - rh)
    y = y - rh - 10 * mm

    # Badges & Achievements
    badges = list(MemberBadge.objects.filter(member=member, is_active=True).select_related('badge'))
    achievements = list(MemberAchievement.objects.filter(member=member, is_active=True).select_related('achievement'))
    p.setFont('Helvetica-Bold', 11)
    p.drawString(18 * mm, y, 'Badges & Achievements')
    y -= 4 * mm

    ba_data = [['Active Badges', 'Active Achievements']]
    max_rows = max(len(badges), len(achievements), 1)
    for i in range(max_rows):
        b_name = badges[i].badge.name if i < len(badges) else ('None' if i == 0 else '')
        a_name = achievements[i].achievement.name if i < len(achievements) else ('None' if i == 0 else '')
        ba_data.append([b_name, a_name])

    ba_table = Table(ba_data, colWidths=[87 * mm, 87 * mm])
    ba_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#0D9488')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 8.5),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#CBD5E1')),
        ('PADDING', (0, 0), (-1, -1), 5),
    ]))
    bw, bh = ba_table.wrapOn(p, width, height)
    ba_table.drawOn(p, 18 * mm, y - bh)
    y = y - bh - 10 * mm

    # Attendance & Certificates
    cert_count = Certificate.objects.filter(member=member).count()
    att_count = EventAttendance.objects.filter(member=member, status='present').count()
    p.setFont('Helvetica-Bold', 10)
    p.drawString(18 * mm, y, f'Certificates Issued: {cert_count}    |    Events Attended: {att_count}')

    p.setFont('Helvetica-Oblique', 8)
    p.setFillColor(colors.HexColor('#64748B'))
    p.drawString(18 * mm, 16 * mm, 'Bharat Scouts and Guides - Karnataka State ERP | Official Digital Progress Card')

    p.showPage()
    p.save()
    pdf_bytes = buffer.getvalue()
    buffer.close()
    response = HttpResponse(pdf_bytes, content_type='application/pdf')
    response['Content-Disposition'] = f'inline; filename="progress_card_{member.pk}.pdf"'
    return response


def _render_progress_card_html(request, member):
    badges = list(MemberBadge.objects.filter(member=member, is_active=True).select_related('badge'))
    achievements = list(MemberAchievement.objects.filter(member=member, is_active=True).select_related('achievement'))
    results = list(ExamResult.objects.filter(exam_request__member=member).select_related('exam_request__exam__subject'))
    result_rows = []
    pct_sum = 0.0
    passed_count = 0
    for r in results:
        max_m = float(r.exam_request.exam.max_marks or 100)
        pct = round((float(r.marks_obtained) / max_m) * 100, 1) if max_m > 0 else 0.0
        pct_sum += pct
        if r.result_status == ResultStatus.PASS:
            passed_count += 1
        result_rows.append({'result': r, 'pct': min(pct, 100.0)})
    avg_pct = round(pct_sum / len(results), 1) if results else 0.0
    return render(request, 'reports/progress_card.html', {
        'member': member,
        'badges': badges,
        'achievements': achievements,
        'results': results,
        'result_rows': result_rows,
        'passed_count': passed_count,
        'avg_pct': avg_pct,
        'cert_count': Certificate.objects.filter(member=member).count(),
        'att_count': EventAttendance.objects.filter(member=member, status='present').count(),
    })


@login_required
def progress_card_view(request, pk):
    qs = scope_queryset(
        Member.objects.select_related('school', 'local_association', 'district_association', 'group'),
        request.user,
        district_field='district_association_id',
        local_field='local_association_id',
        school_field='school_id',
        member_field='pk',
    )
    member = get_object_or_404(qs, pk=pk)
    return _render_progress_card_html(request, member)


@role_required(UserRole.MEMBER)
def my_progress_card_view(request):
    member = getattr(request.user, 'member_profile', None)
    if not member:
        raise PermissionDenied('No member profile linked to your account.')
    return _render_progress_card_html(request, member)


@state_admin_required
def excel_sample_template(request, import_type):
    headers_map = {
        'school': ['Name', 'Local Assoc ID', 'District Assoc ID', 'Phone'],
        'unit_leader': ['School ID', 'Designation ID', 'Full Name', 'Mobile'],
        'member': ['School ID', 'Full Name', 'Mobile', 'Group ID'],
        'exam_result': ['Exam Request ID', 'Marks', 'Grade', 'Status (pass/fail)'],
    }
    headers = headers_map.get(import_type)
    if not headers:
        raise PermissionDenied('Invalid template type.')
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = import_type
    ws.append(headers)
    buf = BytesIO()
    wb.save(buf)
    buf.seek(0)
    resp = HttpResponse(
        buf.read(),
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
    )
    resp['Content-Disposition'] = f'attachment; filename="sample_{import_type}_import.xlsx"'
    return resp


@admin_role_required
def export_report_excel(request):
    user = request.user
    report_type = request.GET.get('report_type', 'members')
    district_id = request.GET.get('district_association', '').strip()
    local_id = request.GET.get('local_association', '').strip()
    school_id = request.GET.get('school', '').strip()

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = report_type

    if report_type == 'schools':
        ws.append(['School Name', 'Local Association', 'District Association', 'Status'])
        qs = scope_queryset(
            School.objects.select_related('local_association', 'district_association'),
            user, district_field='district_association_id', local_field='local_association_id', school_field='pk',
        )
        if district_id:
            qs = qs.filter(district_association_id=district_id)
        if local_id:
            qs = qs.filter(local_association_id=local_id)
        if school_id:
            qs = qs.filter(pk=school_id)
        for s in qs:
            ws.append([s.name, s.local_association.name, s.district_association.name, s.get_approval_status_display()])
    elif report_type == 'leaders':
        ws.append(['Full Name', 'School', 'Designation', 'Mobile'])
        qs = scope_queryset(
            UnitLeader.objects.select_related('school', 'designation'),
            user, district_field='school__district_association_id', local_field='school__local_association_id', school_field='school_id',
        )
        if district_id:
            qs = qs.filter(school__district_association_id=district_id)
        if local_id:
            qs = qs.filter(school__local_association_id=local_id)
        if school_id:
            qs = qs.filter(school_id=school_id)
        for l in qs:
            ws.append([l.full_name, l.school.name, l.designation.name, l.mobile_number])
    elif report_type == 'results':
        ws.append(['Member', 'Exam', 'Marks', 'Grade', 'Status'])
        qs = scope_queryset(
            ExamResult.objects.select_related('exam_request__exam', 'exam_request__member'),
            user, district_field='exam_request__member__district_association_id',
            local_field='exam_request__member__local_association_id', school_field='exam_request__member__school_id',
        )
        if district_id:
            qs = qs.filter(exam_request__member__district_association_id=district_id)
        if local_id:
            qs = qs.filter(exam_request__member__local_association_id=local_id)
        if school_id:
            qs = qs.filter(exam_request__member__school_id=school_id)
        for r in qs:
            ws.append([r.exam_request.member.full_name, r.exam_request.exam.name, float(r.marks_obtained), r.grade, r.get_result_status_display()])
    else:
        ws.append(['Member Name', 'School', 'Local Association', 'District Association', 'Mobile', 'Status'])
        qs = scope_queryset(
            Member.objects.select_related('school', 'local_association', 'district_association'),
            user, district_field='district_association_id', local_field='local_association_id', school_field='school_id',
        )
        if district_id:
            qs = qs.filter(district_association_id=district_id)
        if local_id:
            qs = qs.filter(local_association_id=local_id)
        if school_id:
            qs = qs.filter(school_id=school_id)
        for m in qs:
            ws.append([m.full_name, m.school.name, m.local_association.name, m.district_association.name, m.mobile_number, m.get_approval_status_display()])

    buf = BytesIO()
    wb.save(buf)
    buf.seek(0)
    resp = HttpResponse(
        buf.read(),
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
    )
    resp['Content-Disposition'] = f'attachment; filename="bsg_{report_type}_report.xlsx"'
    return resp


@login_required
def member_progress_card_pdf(request, pk):
    qs = scope_queryset(
        Member.objects.select_related('school', 'local_association', 'district_association', 'group'),
        request.user,
        district_field='district_association_id',
        local_field='local_association_id',
        school_field='school_id',
        member_field='pk',
    )
    member = get_object_or_404(qs, pk=pk)
    return _render_progress_card_pdf(member)


@role_required(UserRole.MEMBER)
def my_progress_card_pdf(request):
    member = getattr(request.user, 'member_profile', None)
    if not member:
        raise PermissionDenied('No member profile linked to your account.')
    return _render_progress_card_pdf(member)
