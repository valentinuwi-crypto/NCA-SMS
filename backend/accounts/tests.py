from datetime import date
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from academics.models import (
    AcademicYear,
    Attendance,
    ClassSubject,
    Exam,
    Mark,
    Note,
    Payment,
    Report,
    Subject,
    Term,
)
from school.models import Enrollment, SchoolClass, Student

User = get_user_model()


class DashboardTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user(
            username='dashboard-admin', password='TestPass123!', role=User.Roles.ADMIN
        )
        self.teacher = User.objects.create_user(
            username='dashboard-teacher', password='TestPass123!', role=User.Roles.TEACHER
        )
        self.other_teacher = User.objects.create_user(
            username='dashboard-other', password='TestPass123!', role=User.Roles.TEACHER
        )

        self.year = AcademicYear.objects.create(name='2031', is_active=True)
        self.term = Term.objects.create(
            academic_year=self.year, name='Term 1', order=1, is_active=True
        )
        self.my_class = SchoolClass.objects.create(
            name='Primary 6', class_teacher=self.teacher
        )
        self.other_class = SchoolClass.objects.create(
            name='Primary 7', class_teacher=self.other_teacher
        )

        self.student = Student.objects.create(
            first_name='Aline', last_name='Uwimana', gender=Student.Gender.FEMALE,
            date_of_birth=date(2014, 6, 15), school_class=self.my_class,
            province='Western', district='Nyabihu', sector='Mukaira',
            cell='Gihondo', village='Ntare',
        )
        self.other_student = Student.objects.create(
            first_name='John', last_name='Doe', gender=Student.Gender.MALE,
            date_of_birth=date(2013, 4, 10), school_class=self.other_class,
            province='Western', district='Nyabihu', sector='Mukaira',
            cell='Gihondo', village='Ntare',
        )
        Enrollment.objects.create(
            student=self.student, school_class=self.my_class, academic_year=self.year
        )
        Enrollment.objects.create(
            student=self.other_student, school_class=self.other_class, academic_year=self.year
        )

        self.subject = Subject.objects.create(name='English', code='ENG')
        ClassSubject.objects.create(
            school_class=self.my_class, subject=self.subject, term=self.term,
            teacher=self.teacher,
        )
        Mark.objects.create(
            student=self.student, subject=self.subject, school_class=self.my_class,
            term=self.term, assessment_name='Midterm', score=Decimal('18'),
            max_score=Decimal('20'),
        )
        Attendance.objects.create(
            student=self.student, school_class=self.my_class, term=self.term,
            date=date(2031, 2, 1), status=Attendance.Status.PRESENT,
        )
        Payment.objects.create(
            student=self.student, term=self.term, amount=Decimal('100.00'),
            status=Payment.Status.PAID, payment_date=date(2031, 2, 1),
        )
        Note.objects.create(title='English notes', subject=self.subject)
        Exam.objects.create(
            title='Midterm exam', subject=self.subject, school_class=self.my_class,
            term=self.term, status=Exam.Status.COMPLETED,
        )
        Report.objects.create(
            title='Term report', report_type=Report.ReportType.ACADEMIC,
            student=self.student, school_class=self.my_class, term=self.term,
            summary='Good progress.',
        )

    def test_dashboard_requires_login(self):
        response = self.client.get(reverse('dashboard'))
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse('login'), response.url)

    def test_admin_dashboard_shows_module_summary_and_charts(self):
        self.client.force_login(self.admin)
        response = self.client.get(reverse('dashboard'))

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context['is_admin'])
        stats = response.context['stats']
        self.assertEqual(stats['students'], 2)
        self.assertGreaterEqual(stats['classes'], 2)
        self.assertEqual(stats['marks'], 1)
        self.assertEqual(stats['attendance'], 1)
        self.assertEqual(stats['payments'], 1)
        self.assertEqual(stats['class_teachers'], 2)
        self.assertEqual(stats['active_enrollments'], 2)

        self.assertContains(response, 'Records by module')
        self.assertContains(response, 'Gender distribution')
        self.assertContains(response, 'Enrollment decisions')
        self.assertContains(response, 'Payment status')
        self.assertContains(response, 'conic-gradient')
        self.assertContains(response, 'Primary 6')

    def test_teacher_dashboard_is_scoped_to_their_classes(self):
        self.client.force_login(self.teacher)
        response = self.client.get(reverse('dashboard'))

        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.context['is_admin'])
        stats = response.context['stats']
        self.assertEqual(stats['classes'], 1)
        self.assertEqual(stats['students'], 1)
        self.assertEqual(stats['marks'], 1)
        self.assertEqual(stats['payments'], 0)
        self.assertContains(response, 'Attendance register')
        self.assertNotContains(response, 'Payment status')

    def test_dashboard_renders_when_there_is_no_data(self):
        for model in (
            Report, Payment, Attendance, Mark, ClassSubject, Enrollment,
            Exam, Note, Student, Subject, Term, AcademicYear,
        ):
            model.objects.all().delete()

        self.client.force_login(self.admin)
        response = self.client.get(reverse('dashboard'))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['stats']['students'], 0)
        self.assertContains(response, 'No records yet')
        self.assertContains(response, 'No placements recorded for this year yet')
