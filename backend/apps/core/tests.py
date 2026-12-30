from datetime import date
from io import BytesIO

import openpyxl
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.urls import reverse

from apps.accounts.models import User, UserRole
from apps.communication.models import CircularCategory, SupportTicket, TicketStatus
from apps.core.models import ApprovalStatus, get_approval_history
from apps.events.models import CensusRecord, Certificate, Event
from apps.exams.models import Achievement, Badge, Exam, ExamQuestion, ExamRequest, ExamResult, MemberAchievement, MemberBadge
from apps.masters.models import (
    City, Designation, District, DistrictAssociation, EducationType,
    Group, LocalAssociation, School, State, Subject, UnitLeader,
)
from apps.membership.models import Member, PublicRegistration


class BSGERPEndToEndTests(TestCase):
    def setUp(self):
        self.state = State.objects.create(name='Karnataka', code='KA')
        self.district = District.objects.create(state=self.state, name='Bengaluru Urban')
        self.city = City.objects.create(district=self.district, name='Bengaluru')
        self.edu_type = EducationType.objects.create(name='High School')
        self.designation = Designation.objects.create(name='Scout Master')
        self.group = Group.objects.create(name='Scouts')
        self.subject = Subject.objects.create(name='Pioneering')

        self.dist_assoc = DistrictAssociation.objects.create(
            district=self.district, name='Bengaluru District Assoc', code='BLR-DA'
        )
        self.other_dist_assoc = DistrictAssociation.objects.create(
            district=self.district, name='Mysuru District Assoc', code='MYS-DA'
        )
        self.local_assoc = LocalAssociation.objects.create(
            district_association=self.dist_assoc,
            name='South Local Assoc',
            code='SL-01',
            approval_status=ApprovalStatus.APPROVED,
            is_active=True,
        )
        self.school = School.objects.create(
            local_association=self.local_assoc,
            district_association=self.dist_assoc,
            city=self.city,
            education_type=self.edu_type,
            name='Govt High School',
            approval_status=ApprovalStatus.APPROVED,
            is_active=True,
        )

        # Users for all 5 roles
        self.state_user = User.objects.create_superuser('9000000001', 'pass1234', full_name='State Admin')
        self.dist_user = User.objects.create_user(
            '9000000002', 'pass1234', full_name='District Admin',
            role=UserRole.DISTRICT_ASSOC, district_association=self.dist_assoc,
        )
        self.other_dist_user = User.objects.create_user(
            '9000000099', 'pass1234', full_name='Other District Admin',
            role=UserRole.DISTRICT_ASSOC, district_association=self.other_dist_assoc,
        )
        self.local_user = User.objects.create_user(
            '9000000003', 'pass1234', full_name='Local Admin',
            role=UserRole.LOCAL_ASSOC, local_association=self.local_assoc,
            district_association=self.dist_assoc,
        )
        self.school_user = User.objects.create_user(
            '9000000004', 'pass1234', full_name='School Admin',
            role=UserRole.SCHOOL, school=self.school,
            local_association=self.local_assoc, district_association=self.dist_assoc,
        )

    def test_mobile_login_and_dashboard_routing(self):
        resp = self.client.post(reverse('accounts:login'), {'mobile_number': '9000000001', 'password': 'pass1234'})
        self.assertRedirects(resp, reverse('accounts:dashboard_redirect'), fetch_redirect_response=False)
        resp_dash = self.client.get(reverse('accounts:admin_dashboard'))
        self.assertEqual(resp_dash.status_code, 200)

        # Member cannot access admin dashboard
        member_user = User.objects.create_user('9000000005', 'pass1234', full_name='Scout One', role=UserRole.MEMBER)
        self.client.force_login(member_user)
        self.assertEqual(self.client.get(reverse('accounts:admin_dashboard')).status_code, 403)
        self.assertEqual(self.client.get(reverse('accounts:member_dashboard')).status_code, 200)

    def test_local_assoc_and_school_approval_workflows(self):
        # Local Association -> State
        self.client.force_login(self.state_user)
        self.client.post(reverse('masters:local_assoc_create'), {
            'district_association': self.dist_assoc.pk,
            'name': 'North Local Assoc',
            'code': 'NL-01',
        })
        la = LocalAssociation.objects.get(name='North Local Assoc')
        self.assertEqual(la.approval_status, ApprovalStatus.PENDING_STATE)
        self.assertFalse(la.is_active)

        self.client.post(reverse('masters:local_assoc_review', args=[la.pk]), {
            'action': 'approve', 'remarks': 'Verified',
        })
        la.refresh_from_db()
        self.assertEqual(la.approval_status, ApprovalStatus.APPROVED)
        self.assertTrue(la.is_active)

        # School: Local submits -> District reviews -> State reviews
        self.client.force_login(self.local_user)
        self.client.post(reverse('masters:school_create'), {
            'local_association': self.local_assoc.pk,
            'district_association': self.dist_assoc.pk,
            'city': self.city.pk,
            'education_type': self.edu_type.pk,
            'name': 'New Vidyalaya',
        })
        school = School.objects.get(name='New Vidyalaya')
        self.assertEqual(school.approval_status, ApprovalStatus.PENDING_DISTRICT)

        # Cross-district isolation check
        self.client.force_login(self.other_dist_user)
        self.assertEqual(self.client.get(reverse('masters:school_review', args=[school.pk])).status_code, 404)

        # District approves
        self.client.force_login(self.dist_user)
        self.client.post(reverse('masters:school_review', args=[school.pk]), {
            'action': 'approve', 'remarks': 'District OK',
        })
        school.refresh_from_db()
        self.assertEqual(school.approval_status, ApprovalStatus.PENDING_STATE)

        # State approves
        self.client.force_login(self.state_user)
        self.client.post(reverse('masters:school_review', args=[school.pk]), {
            'action': 'approve', 'remarks': 'State OK',
        })
        school.refresh_from_db()
        self.assertEqual(school.approval_status, ApprovalStatus.APPROVED)
        self.assertTrue(school.is_active)
        self.assertEqual(get_approval_history(school).count(), 3)

    def test_public_registration_and_member_approval_activates_user(self):
        # 1. Public Registration
        resp = self.client.post(reverse('membership:public_register'), {
            'school': self.school.pk,
            'group': self.group.pk,
            'full_name': 'Arjun Kumar',
            'mobile_number': '9876543210',
            'gender': 'male',
            'password': 'secret123',
        })
        self.assertRedirects(resp, reverse('accounts:login'))
        reg = PublicRegistration.objects.get(mobile_number='9876543210')
        self.assertEqual(reg.status, ApprovalStatus.PENDING_SCHOOL)
        self.assertFalse(reg.user.is_active)

        # Inactive user cannot sign in
        login_resp = self.client.post(reverse('accounts:login'), {'mobile_number': '9876543210', 'password': 'secret123'})
        self.assertEqual(login_resp.status_code, 200)
        self.assertContains(login_resp, 'inactive or pending approval')

        # 2. School approves public registration -> creates pending Member
        self.client.force_login(self.school_user)
        self.client.post(reverse('membership:public_registration_review', args=[reg.pk]), {
            'action': 'approve', 'remarks': 'Student verified',
        })
        member = Member.objects.get(mobile_number='9876543210')
        self.assertEqual(member.approval_status, ApprovalStatus.PENDING_LOCAL)
        self.assertFalse(member.is_active)

        # 3. Local Association approves
        self.client.force_login(self.local_user)
        self.client.post(reverse('membership:member_review', args=[member.pk]), {
            'action': 'approve', 'remarks': 'Local OK',
        })
        member.refresh_from_db()
        self.assertEqual(member.approval_status, ApprovalStatus.PENDING_DISTRICT)

        # 4. District Association approves
        self.client.force_login(self.dist_user)
        self.client.post(reverse('membership:member_review', args=[member.pk]), {
            'action': 'approve', 'remarks': 'District OK',
        })
        member.refresh_from_db()
        self.assertEqual(member.approval_status, ApprovalStatus.PENDING_STATE)

        # 5. State approves -> activates Member and User
        self.client.force_login(self.state_user)
        self.client.post(reverse('membership:member_review', args=[member.pk]), {
            'action': 'approve', 'remarks': 'Final approval',
        })
        member.refresh_from_db()
        member.user.refresh_from_db()
        self.assertEqual(member.approval_status, ApprovalStatus.APPROVED)
        self.assertTrue(member.is_active)
        self.assertTrue(member.user.is_active)

        # 6. Member can now log in & download Progress Card PDF
        self.client.logout()
        login_ok = self.client.post(reverse('accounts:login'), {'mobile_number': '9876543210', 'password': 'secret123'})
        self.assertRedirects(login_ok, reverse('accounts:dashboard_redirect'), fetch_redirect_response=False)
        pdf_resp = self.client.get(reverse('reports:my_progress_card_pdf'))
        self.assertEqual(pdf_resp.status_code, 200)
        self.assertEqual(pdf_resp['Content-Type'], 'application/pdf')

    def test_exam_achievement_and_badge_workflows(self):
        member_user = User.objects.create_user('9111111111', 'pass1234', full_name='Guide Priya', role=UserRole.MEMBER)
        member = Member.objects.create(
            user=member_user,
            school=self.school,
            local_association=self.local_assoc,
            district_association=self.dist_assoc,
            group=self.group,
            full_name='Guide Priya',
            mobile_number='9111111111',
            approval_status=ApprovalStatus.APPROVED,
            is_active=True,
        )
        exam = Exam.objects.create(name='Rajya Puraskar Exam', subject=self.subject, group=self.group)
        ach = Achievement.objects.create(name='Rajya Puraskar')
        badge = Badge.objects.create(name='First Aid', group=self.group)

        # Submit Exam Request with linked Achievement
        self.client.force_login(self.school_user)
        self.client.post(reverse('exams:exam_request_create'), {
            'exam': exam.pk, 'member': member.pk, 'achievement': ach.pk, 'remarks': 'Ready',
        })
        req = ExamRequest.objects.get(member=member, exam=exam)
        self.assertIsNotNone(req.linked_achievement)
        self.assertFalse(req.linked_achievement.is_active)

        # Local -> District -> State
        self.client.force_login(self.local_user)
        self.client.post(reverse('exams:exam_request_review', args=[req.pk]), {'action': 'approve', 'remarks': 'OK'})
        self.client.force_login(self.dist_user)
        self.client.post(reverse('exams:exam_request_review', args=[req.pk]), {'action': 'approve', 'remarks': 'OK'})
        self.client.force_login(self.state_user)
        self.client.post(reverse('exams:exam_request_review', args=[req.pk]), {'action': 'approve', 'remarks': 'OK'})

        req.refresh_from_db()
        req.linked_achievement.refresh_from_db()
        self.assertEqual(req.approval_status, ApprovalStatus.APPROVED)
        self.assertTrue(req.linked_achievement.is_active)

        # Badge assignment -> Local -> District -> State
        self.client.force_login(self.school_user)
        self.client.post(reverse('exams:badge_assign'), {'member': member.pk, 'badge': badge.pk})
        mb = MemberBadge.objects.get(member=member, badge=badge)
        self.client.force_login(self.local_user)
        self.client.post(reverse('exams:badge_review', args=[mb.pk]), {'action': 'approve', 'remarks': 'OK'})
        self.client.force_login(self.dist_user)
        self.client.post(reverse('exams:badge_review', args=[mb.pk]), {'action': 'approve', 'remarks': 'OK'})
        self.client.force_login(self.state_user)
        self.client.post(reverse('exams:badge_review', args=[mb.pk]), {'action': 'approve', 'remarks': 'OK'})
        mb.refresh_from_db()
        self.assertTrue(mb.is_active)

        # Online Exam: State Admin adds questions -> Student takes online exam -> Auto-graded ExamResult
        self.client.force_login(self.state_user)
        self.client.post(reverse('exams:exam_questions', args=[exam.pk]), {
            'question_text': 'Who founded Scouting?',
            'option_a': 'Baden-Powell',
            'option_b': 'Newton',
            'option_c': 'Einstein',
            'option_d': 'Edison',
            'correct_option': 'A',
            'marks': '40',
            'order': '1',
        })
        q1 = ExamQuestion.objects.get(exam=exam)
        self.client.force_login(member_user)
        self.client.post(reverse('exams:take_online_exam', args=[req.pk]), {
            f'question_{q1.pk}': 'A',
        })
        res = ExamResult.objects.get(exam_request=req)
        self.assertEqual(float(res.marks_obtained), 40.0)
        self.assertEqual(res.result_status, 'pass')

    def test_events_census_certificates_tickets_and_excel_import(self):
        member_user = User.objects.create_user('9222222222', 'pass1234', full_name='Scout Ravi', role=UserRole.MEMBER)
        member = Member.objects.create(
            user=member_user,
            school=self.school,
            local_association=self.local_assoc,
            district_association=self.dist_assoc,
            group=self.group,
            full_name='Scout Ravi',
            mobile_number='9222222222',
            approval_status=ApprovalStatus.APPROVED,
            is_active=True,
        )

        # Event & Attendance
        self.client.force_login(self.state_user)
        self.client.post(reverse('events:event_create'), {
            'title': 'State Jamboree', 'event_date': '2026-12-30', 'venue': 'Bengaluru', 'is_active': True,
        })
        ev = Event.objects.get(title='State Jamboree')
        self.client.post(reverse('events:event_attendance', args=[ev.pk]), {
            'member': member.pk, 'status': 'present', 'remarks': 'On time',
        })
        self.assertEqual(ev.attendances.count(), 1)

        # Census
        self.client.force_login(self.school_user)
        self.client.post(reverse('events:census_create'), {
            'school': self.school.pk, 'census_year': 2026, 'group': self.group.pk,
            'total_boys': 20, 'total_girls': 15, 'total_unit_leaders': 2,
        })
        self.assertEqual(CensusRecord.objects.get(census_year=2026).total_members, 35)

        # Certificate
        self.client.force_login(self.state_user)
        cert_file = SimpleUploadedFile('cert.pdf', b'%PDF-1.4 test', content_type='application/pdf')
        self.client.post(reverse('events:certificate_create'), {
            'member': member.pk, 'title': 'Camp Certificate', 'certificate_file': cert_file,
        })
        self.assertEqual(Certificate.objects.filter(member=member).count(), 1)

        # Support Ticket: Member creates, Admin replies & closes
        self.client.force_login(member_user)
        self.client.post(reverse('communication:ticket_create'), {
            'subject': 'Name correction', 'description': 'Please fix spelling.',
        })
        ticket = SupportTicket.objects.get(created_by=member_user)
        self.assertEqual(ticket.status, TicketStatus.OPEN)

        self.client.force_login(self.state_user)
        self.client.post(reverse('communication:ticket_detail', args=[ticket.pk]), {'message': 'Updated!'})
        ticket.refresh_from_db()
        self.assertEqual(ticket.status, TicketStatus.IN_PROGRESS)
        self.client.post(reverse('communication:ticket_close', args=[ticket.pk]))
        ticket.refresh_from_db()
        self.assertEqual(ticket.status, TicketStatus.CLOSED)

        # Excel Import (Unit Leaders)
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.append(['School ID', 'Designation ID', 'Full Name', 'Mobile'])
        ws.append([str(self.school.pk), str(self.designation.pk), 'Leader Mahesh', '9333333333'])
        buf = BytesIO()
        wb.save(buf)
        buf.seek(0)
        xlsx = SimpleUploadedFile('leaders.xlsx', buf.read(), content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
        self.client.post(reverse('reports:excel_import'), {'import_type': 'unit_leader', 'file': xlsx})
        self.assertTrue(UnitLeader.objects.filter(full_name='Leader Mahesh').exists())
