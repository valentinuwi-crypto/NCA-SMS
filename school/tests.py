from datetime import date

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from academics.models import AcademicYear
from .models import Announcement, Enrollment, Parent, SchoolClass, SchoolProfile, Student

User = get_user_model()


class SchoolManagementTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user(
            username='school-admin', password='TestPass123!', role=User.Roles.ADMIN
        )
        self.teacher = User.objects.create_user(
            username='school-teacher', password='TestPass123!', role=User.Roles.TEACHER
        )
        self.year = AcademicYear.objects.create(name='2030', is_active=True)
        self.client.force_login(self.admin)

    def registration_payload(self, school_class=None, first_name='Aline', academic_year=None):
        return {
            'academic_year': (academic_year or self.year).pk,
            'first_name': first_name,
            'last_name': 'Uwimana',
            'gender': 'FEMALE',
            'date_of_birth': '2014-06-15',
            'school_class': school_class.pk if school_class else '',
            'province': 'Western', 'district': 'Nyabihu', 'sector': 'Mukaira',
            'cell': 'Gihondo', 'village': 'Ntare', 'admission_date': '2030-01-10',
            'father_name': 'Jean Baptiste', 'father_phone': '0780000001',
            'father_id_number': f'TEST-FATHER-{first_name}',
            'mother_name': 'Marie Claire', 'mother_phone': '0780000002',
            'mother_id_number': f'TEST-MOTHER-{first_name}',
        }

    def test_pages_require_login(self):
        self.client.logout()
        for url_name in ['students_home', 'class_list', 'student_list', 'registration', 'registration_list']:
            with self.subTest(url_name=url_name):
                response = self.client.get(reverse(url_name))
                self.assertEqual(response.status_code, 302)
                self.assertIn(reverse('login'), response.url)

    def test_admin_and_teacher_can_open_school_pages(self):
        for url_name in ['students_home', 'class_list', 'student_list', 'registration', 'registration_list']:
            with self.subTest(url_name=url_name):
                self.assertEqual(self.client.get(reverse(url_name)).status_code, 200)

        self.client.force_login(self.teacher)
        for url_name in ['students_home', 'class_list', 'student_list', 'registration', 'registration_list']:
            with self.subTest(teacher_url=url_name):
                self.assertEqual(self.client.get(reverse(url_name)).status_code, 200)

    def test_standalone_parent_page_is_removed(self):
        self.assertEqual(self.client.get('/parents/').status_code, 404)

    def test_class_creation(self):
        response = self.client.post(reverse('class_create'), {
            'name': 'Primary 7A',
            'grade_level': 'Primary 7',
            'section': 'A',
            'class_teacher': '',
            'capacity': '45',
        })
        self.assertEqual(response.status_code, 302)
        school_class = SchoolClass.objects.get(name='Primary 7A')
        self.assertEqual(school_class.grade_level, 'Primary 7')
        self.assertEqual(school_class.capacity, 45)

    def test_registration_creates_learner_parents_and_address(self):
        school_class = SchoolClass.objects.create(
            name='Primary 6B', grade_level='Primary 6', section='B'
        )
        response = self.client.post(reverse('registration'), {
            'academic_year': self.year.pk,
            'first_name': 'Aline',
            'last_name': 'Uwimana',
            'gender': 'FEMALE',
            'date_of_birth': '2014-06-15',
            'school_class': school_class.pk,
            'province': 'Western',
            'district': 'Nyabihu',
            'sector': 'Mukaira',
            'cell': 'Gihondo',
            'village': 'Ntare',
            'admission_date': '2030-01-10',
            'father_name': 'Jean Baptiste',
            'father_phone': '0780000001',
            'father_id_number': 'TEST-FATHER-001',
            'mother_name': 'Marie Claire',
            'mother_phone': '0780000002',
            'mother_id_number': 'TEST-MOTHER-001',
        })
        self.assertEqual(response.status_code, 302)

        student = Student.objects.get(first_name='Aline', last_name='Uwimana')
        self.assertEqual(student.school_class, school_class)
        enrollment = Enrollment.objects.get(student=student, academic_year=self.year)
        self.assertEqual(enrollment.school_class, school_class)
        self.assertEqual(enrollment.status, Enrollment.Status.ACTIVE)
        self.assertEqual(student.gender, Student.Gender.FEMALE)
        self.assertEqual(student.date_of_birth.isoformat(), '2014-06-15')
        self.assertEqual(student.village, 'Ntare')
        self.assertEqual(student.father.id_number, 'TEST-FATHER-001')
        self.assertEqual(student.mother.id_number, 'TEST-MOTHER-001')
        self.assertEqual(
            Parent.objects.filter(
                id_number__in=['TEST-FATHER-001', 'TEST-MOTHER-001']
            ).count(), 2
        )

    def test_reusing_a_parent_id_updates_the_existing_parent(self):
        school_class = SchoolClass.objects.create(name='Primary 5A')
        payload = {
            'academic_year': self.year.pk,
            'first_name': 'First',
            'last_name': 'Child',
            'gender': 'MALE',
            'date_of_birth': '2013-01-01',
            'school_class': school_class.pk,
            'province': 'Western', 'district': 'Nyabihu', 'sector': 'Mukaira',
            'cell': 'Gihondo', 'village': 'Ntare', 'admission_date': '2030-01-10',
            'father_name': 'Parent One', 'father_phone': '0781111111',
            'father_id_number': 'SHARED-FATHER-ID',
            'mother_name': 'Mother One', 'mother_phone': '0782222222',
            'mother_id_number': 'MOTHER-ONE-ID',
        }
        self.assertEqual(self.client.post(reverse('registration'), payload).status_code, 302)
        payload.update({
            'first_name': 'Second',
            'father_name': 'Parent Updated',
            'father_phone': '0783333333',
            'mother_id_number': 'MOTHER-TWO-ID',
        })
        self.assertEqual(self.client.post(reverse('registration'), payload).status_code, 302)

        parent = Parent.objects.get(id_number='SHARED-FATHER-ID')
        self.assertEqual(parent.full_name, 'Parent Updated')
        self.assertEqual(parent.phone_number, '0783333333')
        self.assertEqual(Student.objects.filter(father=parent).count(), 2)

    def test_registration_form_shows_academic_year_dropdown(self):
        response = self.client.get(reverse('registration'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'name="academic_year"')
        self.assertContains(response, '2030')
        self.assertEqual(response.context['form'].fields['academic_year'].initial, self.year.pk)

    def test_registration_requires_a_class(self):
        response = self.client.post(
            reverse('registration'), self.registration_payload(first_name='NoClass')
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn('school_class', response.context['form'].errors)
        self.assertFalse(Student.objects.filter(first_name='NoClass').exists())

    def test_registration_list_shows_class_and_parents(self):
        school_class = SchoolClass.objects.create(
            name='Demo Primary 8', grade_level='Primary 8'
        )
        year = AcademicYear.objects.create(name='2031', is_active=True)
        response = self.client.post(
            reverse('registration'),
            self.registration_payload(
                school_class=school_class, first_name='Listed', academic_year=year
            ),
        )
        self.assertEqual(response.status_code, 302)

        response = self.client.get(reverse('registration_list'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Listed Uwimana')
        self.assertContains(response, 'Demo Primary 8')
        self.assertContains(response, '2031')
        self.assertContains(response, 'Jean Baptiste')

    def test_default_classes_are_available_in_registration(self):
        expected_names = ['NURSERY'] + [f'PRIMARY {number}' for number in range(1, 7)]
        for name in expected_names:
            with self.subTest(name=name):
                self.assertTrue(SchoolClass.objects.filter(name=name).exists())

        response = self.client.get(reverse('registration'))
        self.assertContains(response, 'PRIMARY 3')

    def test_learner_list_shows_class_with_academic_year(self):
        school_class = SchoolClass.objects.create(
            name='Display Class', grade_level='Primary 7'
        )
        year = AcademicYear.objects.create(name='2032', is_active=True)
        student = Student.objects.create(
            first_name='Display', last_name='Learner', gender=Student.Gender.MALE,
            date_of_birth=date(2013, 1, 1), school_class=school_class,
            province='Western', district='Nyabihu', sector='Mukaira',
            cell='Gihondo', village='Ntare',
        )
        Enrollment.objects.create(
            student=student, school_class=school_class, academic_year=year
        )
        response = self.client.get(reverse('student_list'))
        self.assertContains(response, 'Display Class')
        self.assertContains(response, '2032')

    def test_class_with_history_cannot_be_deleted(self):
        school_class = SchoolClass.objects.create(name='History Class')
        response = self.client.post(
            reverse('registration'),
            self.registration_payload(school_class=school_class, first_name='History'),
        )
        self.assertEqual(response.status_code, 302)

        response = self.client.post(
            reverse('class_delete', args=[school_class.pk]), {'post': 'yes'}
        )
        self.assertEqual(response.status_code, 302)
        self.assertTrue(SchoolClass.objects.filter(pk=school_class.pk).exists())

    def test_classes_have_no_academic_year_field(self):
        field_names = {field.name for field in SchoolClass._meta.get_fields()}
        self.assertNotIn('academic_year', field_names)
        self.assertIn('enrollments', field_names)

    def test_promotion_closes_old_year_and_creates_next_year_placement(self):
        primary_six = SchoolClass.objects.create(name='Primary 6')
        primary_seven = SchoolClass.objects.create(name='Primary 7')
        next_year = AcademicYear.objects.create(name='2031')
        response = self.client.post(
            reverse('registration'),
            self.registration_payload(school_class=primary_six, first_name='Promoted'),
        )
        self.assertEqual(response.status_code, 302)
        student = Student.objects.get(first_name='Promoted', last_name='Uwimana')

        response = self.client.post(reverse('promotion_decisions'), {
            'academic_year': self.year.pk,
            'next_academic_year': next_year.pk,
            f'decision_{student.enrollments.get(academic_year=self.year).pk}': 'PROMOTED',
            f'target_class_{student.enrollments.get(academic_year=self.year).pk}': primary_seven.pk,
        })
        self.assertEqual(response.status_code, 302)

        old = Enrollment.objects.get(student=student, academic_year=self.year)
        new = Enrollment.objects.get(student=student, academic_year=next_year)
        self.assertEqual(old.status, Enrollment.Status.PROMOTED)
        self.assertIsNotNone(old.decision_date)
        self.assertEqual(new.school_class, primary_seven)
        self.assertEqual(new.status, Enrollment.Status.ACTIVE)
        student.refresh_from_db()
        self.assertEqual(student.school_class, primary_seven)
        self.assertEqual(student.current_enrollment, new)

    def test_repeat_keeps_the_student_in_the_same_class_for_the_next_year(self):
        school_class = SchoolClass.objects.create(name='Primary 5')
        next_year = AcademicYear.objects.create(name='2031')
        response = self.client.post(
            reverse('registration'),
            self.registration_payload(school_class=school_class, first_name='Repeated'),
        )
        self.assertEqual(response.status_code, 302)
        student = Student.objects.get(first_name='Repeated', last_name='Uwimana')
        enrollment = student.enrollments.get(academic_year=self.year)

        response = self.client.post(reverse('promotion_decisions'), {
            'academic_year': self.year.pk,
            'next_academic_year': next_year.pk,
            f'decision_{enrollment.pk}': 'REPEATED',
        })
        self.assertEqual(response.status_code, 302)
        self.assertEqual(
            Enrollment.objects.get(student=student, academic_year=next_year).school_class,
            school_class,
        )
        self.assertEqual(
            Enrollment.objects.get(student=student, academic_year=self.year).status,
            Enrollment.Status.REPEATED,
        )

    def test_promotion_pages_are_admin_only(self):
        self.client.force_login(self.teacher)
        for url_name in [
            'enrollment_list', 'enrollment_create', 'promotion_decisions',
        ]:
            with self.subTest(url_name=url_name):
                response = self.client.get(reverse(url_name))
                self.assertEqual(response.status_code, 302)
                self.assertEqual(response.url, reverse('dashboard'))

        self.client.force_login(self.admin)
        for url_name in [
            'enrollment_list', 'enrollment_create', 'promotion_decisions',
        ]:
            with self.subTest(admin_url_name=url_name):
                self.assertEqual(self.client.get(reverse(url_name)).status_code, 200)

    def test_promotion_requires_next_year_for_promote_or_repeat(self):
        school_class = SchoolClass.objects.create(name='Primary 6')
        response = self.client.post(
            reverse('registration'),
            self.registration_payload(school_class=school_class, first_name='NoNextYear'),
        )
        self.assertEqual(response.status_code, 302)
        student = Student.objects.get(first_name='NoNextYear', last_name='Uwimana')
        enrollment = student.enrollments.get(academic_year=self.year)

        response = self.client.post(reverse('promotion_decisions'), {
            'academic_year': self.year.pk,
            f'decision_{enrollment.pk}': 'PROMOTED',
        })
        self.assertEqual(response.status_code, 302)
        enrollment.refresh_from_db()
        self.assertEqual(enrollment.status, Enrollment.Status.ACTIVE)
        self.assertFalse(
            Enrollment.objects.filter(student=student).exclude(pk=enrollment.pk).exists()
        )


class SiteHeaderFooterTests(TestCase):
    def setUp(self):
        SchoolProfile.objects.update_or_create(
            pk=1,
            defaults={
                'school_name': 'NCA Test School',
                'tagline': 'Learning with purpose',
                'phone': '0780000999',
                'email': 'info@example.org',
                'address': 'Nyabihu, Rwanda',
            },
        )
        Announcement.objects.all().delete()
        self.notice = Announcement.objects.create(
            title='Test notice', message='Bring your books', is_active=True
        )

    def test_header_and_footer_render_on_public_pages(self):
        response = self.client.get(reverse('home'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'NCA Test School')
        self.assertContains(response, 'Learning with purpose')
        self.assertContains(response, '0780000999')
        self.assertContains(response, 'info@example.org')
        self.assertContains(response, 'Test notice')
        self.assertContains(response, 'Quick links')
        self.assertContains(response, 'NCA-School-Management-System')
        self.assertContains(response, 'class="site-header')

    def test_inactive_and_expired_announcements_are_hidden(self):
        Announcement.objects.create(title='Hidden notice', is_active=False)
        Announcement.objects.create(
            title='Old notice', is_active=True, end_date=date(2020, 1, 1)
        )

        response = self.client.get(reverse('home'))

        self.assertContains(response, 'Test notice')
        self.assertNotContains(response, 'Hidden notice')
        self.assertNotContains(response, 'Old notice')

    def test_header_and_footer_render_for_logged_in_users(self):
        user = User.objects.create_user(
            username='chrome-user', password='TestPass123!', role=User.Roles.ADMIN
        )
        self.client.force_login(user)

        response = self.client.get(reverse('dashboard'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Test notice')
        self.assertContains(response, 'class="site-footer')
        self.assertContains(response, 'Admin settings')
