import csv
import io

from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.urls import reverse
from django.utils.dateparse import parse_date

from school.models import SchoolClass, Student

from .models import AcademicYear, Attendance, ClassSubject, Exam, Mark, Note, Subject, Term

User = get_user_model()


class AcademicTestDataMixin:
    def create_users(self):
        self.admin = User.objects.create_user(
            username='admin-test', password='TestPass123!', role=User.Roles.ADMIN
        )
        self.teacher = User.objects.create_user(
            username='teacher-test', password='TestPass123!', role=User.Roles.TEACHER
        )

    def create_structure(self):
        self.year = AcademicYear.objects.create(
            name='2030', start_date=parse_date('2030-01-01'),
            end_date=parse_date('2030-12-31'), is_active=True,
        )
        self.term = Term.objects.create(
            academic_year=self.year, name='Term 1',
            start_date=parse_date('2030-01-01'), end_date=parse_date('2030-04-30'),
            order=1, is_active=True,
        )
        self.subject = Subject.objects.create(name='Mathematics', code='MATH')
        self.school_class = SchoolClass.objects.create(
            name='Test Class', grade_level='Grade 8', section='A',
            capacity=40,
        )
        self.student = Student.objects.create(
            first_name='Test', last_name='Learner', gender=Student.Gender.FEMALE,
            date_of_birth=parse_date('2016-05-10'), school_class=self.school_class,
            province='Western', district='Nyabihu', sector='Mukaira',
            cell='Gihondo', village='Ntare', admission_date=parse_date('2030-01-10'),
        )

    def create_second_student(self):
        return Student.objects.create(
            first_name='Second', last_name='Learner', gender=Student.Gender.MALE,
            date_of_birth=parse_date('2016-07-12'), school_class=self.school_class,
            province='Western', district='Nyabihu', sector='Mukaira',
            cell='Gihondo', village='Ntare', admission_date=parse_date('2030-01-10'),
        )


class AcademicSetupTests(AcademicTestDataMixin, TestCase):
    def setUp(self):
        self.create_users()
        self.client.force_login(self.admin)

    def test_admin_can_open_setup_pages(self):
        for url_name in [
            'academic_year_list', 'academic_year_create',
            'term_list', 'term_create',
            'subject_list', 'subject_create',
            'class_subject_list', 'class_subject_create',
        ]:
            with self.subTest(url_name=url_name):
                response = self.client.get(reverse(url_name))
                self.assertEqual(response.status_code, 200)

    def test_admin_can_create_year_term_subject_and_assignment(self):
        year_name = '2031'
        response = self.client.post(reverse('academic_year_create'), {
            'name': year_name,
            'start_date': '2031-01-01',
            'end_date': '2031-12-31',
            'is_active': 'on',
        })
        self.assertEqual(response.status_code, 302)
        year = AcademicYear.objects.get(name=year_name)

        response = self.client.post(reverse('term_create'), {
            'academic_year': year.pk,
            'name': 'Term 1',
            'start_date': '2031-01-01',
            'end_date': '2031-04-30',
            'order': '1',
            'is_active': 'on',
        })
        self.assertEqual(response.status_code, 302)
        term = Term.objects.get(academic_year=year, name='Term 1')

        response = self.client.post(reverse('subject_create'), {
            'name': 'English', 'code': 'ENG', 'description': '', 'is_active': 'on',
        })
        self.assertEqual(response.status_code, 302)
        subject = Subject.objects.get(name='English')

        school_class = SchoolClass.objects.create(
            name='Assignment Class', grade_level='Grade 9', capacity=30
        )
        response = self.client.post(reverse('class_subject_create'), {
            'school_class': school_class.pk,
            'subject': subject.pk,
            'teacher': self.teacher.pk,
            'term': term.pk,
        })
        self.assertEqual(response.status_code, 302)
        self.assertTrue(
            ClassSubject.objects.filter(
                school_class=school_class, subject=subject, term=term, teacher=self.teacher
            ).exists()
        )

    def test_creating_an_active_term_deactivates_previous_active_term(self):
        self.create_structure()
        new_term = Term.objects.create(
            academic_year=self.year, name='Term 2', is_active=True, order=2
        )
        self.term.refresh_from_db()
        self.assertFalse(self.term.is_active)
        self.assertTrue(new_term.is_active)


class AttendanceRegisterTests(AcademicTestDataMixin, TestCase):
    def setUp(self):
        self.create_users()
        self.create_structure()
        self.client.force_login(self.teacher)

    def test_teacher_can_load_and_populate_register(self):
        response = self.client.get(reverse('attendance_register'), {
            'school_class': self.school_class.pk,
            'date': '2030-02-15',
        })
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.student.full_name)
        self.assertContains(response, f'status_{self.student.pk}')

    def test_bulk_save_creates_linked_records_and_updates_without_duplicates(self):
        url = reverse('attendance_register')
        data = {
            'school_class': self.school_class.pk,
            'date': '2030-02-15',
            f'status_{self.student.pk}': 'ABSENT',
            f'remarks_{self.student.pk}': 'Sick',
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, 302)

        record = Attendance.objects.get(student=self.student, date='2030-02-15')
        self.assertEqual(record.school_class, self.school_class)
        self.assertEqual(record.term, self.term)
        self.assertEqual(record.status, 'ABSENT')
        self.assertEqual(record.remarks, 'Sick')

        data.update({
            f'status_{self.student.pk}': 'PRESENT',
            f'remarks_{self.student.pk}': 'Recovered',
        })
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, 302)
        self.assertEqual(
            Attendance.objects.filter(student=self.student, date='2030-02-15').count(), 1
        )
        record.refresh_from_db()
        self.assertEqual(record.status, 'PRESENT')
        self.assertEqual(record.remarks, 'Recovered')

    def test_register_rejects_save_without_a_valid_class(self):
        response = self.client.post(reverse('attendance_register'), {
            'school_class': '', 'date': '2030-02-15',
        })
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Attendance.objects.filter(student=self.student).exists())


class AcademicRecordLinkTests(AcademicTestDataMixin, TestCase):
    def setUp(self):
        self.create_users()
        self.create_structure()
        self.client.force_login(self.teacher)

    def test_mark_exam_and_note_use_real_foreign_keys(self):
        response = self.client.post(reverse('mark_create'), {
            'student': self.student.pk,
            'subject': self.subject.pk,
            'school_class': self.school_class.pk,
            'term': self.term.pk,
            'assessment_name': 'Midterm',
            'score': '18.50',
            'max_score': '20',
            'grade': 'A',
            'remarks': 'Good work',
        })
        self.assertEqual(response.status_code, 302)
        self.assertTrue(
            Mark.objects.filter(
                student=self.student, subject=self.subject, term=self.term,
                assessment_name='Midterm',
            ).exists()
        )

        response = self.client.post(reverse('exam_create'), {
            'title': 'Midterm Exam',
            'subject': self.subject.pk,
            'school_class': self.school_class.pk,
            'term': self.term.pk,
            'exam_date': '2030-03-01',
            'duration_minutes': '90',
            'status': 'SCHEDULED',
            'instructions': 'Answer all questions',
        })
        self.assertEqual(response.status_code, 302)
        self.assertTrue(
            Exam.objects.filter(
                subject=self.subject, school_class=self.school_class, term=self.term
            ).exists()
        )

        response = self.client.post(reverse('note_create'), {
            'title': 'Study Notes',
            'subject': self.subject.pk,
            'description': 'Chapter 1',
            'resource_url': '',
        })
        self.assertEqual(response.status_code, 302)
        self.assertTrue(Note.objects.filter(title='Study Notes', subject=self.subject).exists())


class AcademicRolePermissionTests(AcademicTestDataMixin, TestCase):
    def setUp(self):
        self.create_users()
        self.create_structure()
        self.client.force_login(self.teacher)

    def test_teacher_cannot_access_admin_only_setup_and_payments(self):
        for url_name in [
            'academic_year_list', 'term_list', 'subject_list',
            'class_subject_list', 'payment_list',
        ]:
            with self.subTest(url_name=url_name):
                response = self.client.get(reverse(url_name))
                self.assertEqual(response.status_code, 302)
                self.assertEqual(response.url, reverse('dashboard'))

    def test_teacher_can_access_teaching_features(self):
        for url_name in [
            'note_list', 'exam_list', 'attendance_list',
            'attendance_register', 'mark_list', 'report_list',
        ]:
            with self.subTest(url_name=url_name):
                response = self.client.get(reverse(url_name))
                self.assertEqual(response.status_code, 200)

    def test_anonymous_user_is_redirected_to_login(self):
        self.client.logout()
        response = self.client.get(reverse('attendance_register'))
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse('login'), response.url)


class MarksRegisterTests(AcademicTestDataMixin, TestCase):
    def setUp(self):
        self.create_users()
        self.create_structure()
        self.second_student = self.create_second_student()
        self.client.force_login(self.teacher)
        self.filter_params = {
            'school_class': self.school_class.pk,
            'subject': self.subject.pk,
            'term': self.term.pk,
            'assessment_name': 'Midterm Test',
            'max_score': '20',
        }

    def payload(self, first_score, second_score):
        data = dict(self.filter_params)
        data[f'score_{self.student.pk}'] = first_score
        data[f'remarks_{self.student.pk}'] = 'Good work'
        data[f'score_{self.second_student.pk}'] = second_score
        return data

    def test_teacher_can_load_bulk_entry_form(self):
        response = self.client.get(reverse('marks_register'), self.filter_params)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.student.full_name)
        self.assertContains(response, self.second_student.full_name)
        self.assertContains(response, f'score_{self.student.pk}')

    def test_bulk_save_creates_and_updates_marks_without_duplicates(self):
        response = self.client.post(reverse('marks_register'), self.payload('18', '12'))
        self.assertEqual(response.status_code, 302)

        first = Mark.objects.get(student=self.student, assessment_name='Midterm Test')
        second = Mark.objects.get(student=self.second_student, assessment_name='Midterm Test')
        self.assertEqual(first.subject, self.subject)
        self.assertEqual(first.term, self.term)
        self.assertEqual(first.school_class, self.school_class)
        self.assertEqual(first.score, 18)
        self.assertEqual(first.max_score, 20)
        self.assertEqual(first.grade, 'A')
        self.assertEqual(first.remarks, 'Good work')
        self.assertEqual(second.grade, 'D')

        response = self.client.post(reverse('marks_register'), self.payload('20', '12'))
        self.assertEqual(response.status_code, 302)
        first.refresh_from_db()
        self.assertEqual(first.score, 20)
        self.assertEqual(first.grade, 'A')
        self.assertEqual(
            Mark.objects.filter(
                student=self.student, subject=self.subject, term=self.term,
                assessment_name='Midterm Test',
            ).count(), 1
        )

    def test_score_above_maximum_is_rejected(self):
        response = self.client.post(reverse('marks_register'), self.payload('25', '12'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'cannot be greater than the maximum score')
        self.assertFalse(Mark.objects.exists())

    def test_blank_score_leaves_learner_unchanged(self):
        response = self.client.post(reverse('marks_register'), self.payload('', '15'))
        self.assertEqual(response.status_code, 302)
        self.assertFalse(Mark.objects.filter(student=self.student).exists())
        self.assertTrue(Mark.objects.filter(student=self.second_student).exists())

    def test_duplicate_mark_for_same_assessment_is_blocked(self):
        Mark.objects.create(
            student=self.student, subject=self.subject, school_class=self.school_class,
            term=self.term, assessment_name='Midterm Test', score=10, max_score=20,
        )
        with transaction.atomic():
            with self.assertRaises(IntegrityError):
                Mark.objects.create(
                    student=self.student, subject=self.subject,
                    school_class=self.school_class, term=self.term,
                    assessment_name='Midterm Test', score=11, max_score=20,
                )


class ReportCardTests(AcademicTestDataMixin, TestCase):
    def setUp(self):
        self.create_users()
        self.create_structure()
        self.second_student = self.create_second_student()
        self.english = Subject.objects.create(name='English', code='ENG')
        self.client.force_login(self.teacher)

        Mark.objects.create(
            student=self.student, subject=self.subject, school_class=self.school_class,
            term=self.term, assessment_name='Midterm', score=18, max_score=20, grade='A',
        )
        Mark.objects.create(
            student=self.student, subject=self.english, school_class=self.school_class,
            term=self.term, assessment_name='Assignment', score=16, max_score=20, grade='B',
        )
        Mark.objects.create(
            student=self.second_student, subject=self.subject,
            school_class=self.school_class, term=self.term,
            assessment_name='Midterm', score=10, max_score=20, grade='F',
        )
        for offset, status in enumerate(['PRESENT', 'PRESENT', 'PRESENT', 'ABSENT']):
            Attendance.objects.create(
                student=self.student, school_class=self.school_class, term=self.term,
                date=parse_date(f'2030-02-{10 + offset}'), status=status,
            )

    def test_class_roster_links_each_learner_to_a_card(self):
        response = self.client.get(reverse('report_card'), {
            'school_class': self.school_class.pk, 'term': self.term.pk,
        })
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.student.full_name)
        self.assertContains(response, self.second_student.full_name)
        self.assertContains(response, 'Open Card')

    def test_report_card_shows_marks_attendance_and_ranking(self):
        response = self.client.get(reverse('report_card'), {
            'school_class': self.school_class.pk,
            'term': self.term.pk,
            'student': self.student.pk,
        })
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Mathematics')
        self.assertContains(response, 'English')
        self.assertContains(response, '85.00%')
        self.assertContains(response, '75.00%')
        self.assertContains(response, 'Print')
        self.assertEqual(response.context['position'], 1)
        self.assertEqual(response.context['attendance_summary']['PRESENT'], 3)
        self.assertEqual(response.context['attendance_summary']['ABSENT'], 1)
        self.assertEqual(len(response.context['subject_rows']), 2)

    def test_generate_all_creates_one_printable_card_per_learner(self):
        response = self.client.get(reverse('report_card'), {
            'school_class': self.school_class.pk,
            'term': self.term.pk,
            'all': '1',
        })
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.context['cards']), 2)
        self.assertContains(response, self.student.full_name)
        self.assertContains(response, self.second_student.full_name)
        self.assertEqual(response.content.decode().count('Term Report Card'), 2)

    def test_report_card_opens_without_filters(self):
        response = self.client.get(reverse('report_card'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Report Cards')
        self.assertIsNone(response.context['selected_card'])
        self.assertEqual(response.context['cards'], [])

    def test_report_card_is_restricted_to_authenticated_teachers_and_admins(self):
        self.client.logout()
        response = self.client.get(reverse('report_card'))
        self.assertEqual(response.status_code, 302)
        self.client.force_login(self.admin)
        response = self.client.get(reverse('report_card'), {
            'school_class': self.school_class.pk, 'term': self.term.pk,
        })
        self.assertEqual(response.status_code, 200)


class GradebookTests(AcademicTestDataMixin, TestCase):
    def row_for(self, response, student):
        return next(
            row for row in response.context['rows']
            if row['student'].pk == student.pk
        )

    def setUp(self):
        self.create_users()
        self.create_structure()
        self.second_student = self.create_second_student()
        self.client.force_login(self.teacher)
        self.english = Subject.objects.create(name='English', code='ENG')
        self.term2 = Term.objects.create(
            academic_year=self.year, name='Term 2', order=2,
            start_date=parse_date('2030-05-01'), end_date=parse_date('2030-08-31'),
        )

        mark_data = [
            (self.student, self.subject, self.term, 'Midterm', 18, 20),
            (self.student, self.english, self.term, 'Assignment', 16, 20),
            (self.second_student, self.subject, self.term, 'Midterm', 10, 20),
            (self.student, self.subject, self.term2, 'Final', 9, 10),
        ]
        for student, subject, term, assessment, score, max_score in mark_data:
            Mark.objects.create(
                student=student, subject=subject, school_class=self.school_class,
                term=term, assessment_name=assessment, score=score, max_score=max_score,
            )

    def test_gradebook_spans_all_subjects_and_terms_by_default(self):
        response = self.client.get(reverse('gradebook'), {
            'school_class': self.school_class.pk,
        })
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            [subject.name for subject in response.context['subjects']],
            ['English', 'Mathematics'],
        )
        first_row = self.row_for(response, self.student)
        self.assertEqual(first_row['overall_average'], 86)
        self.assertEqual(first_row['position'], 1)
        self.assertContains(response, '86.00%')
        self.assertContains(response, 'Academic Gradebook')

    def test_term_filter_narrows_the_gradebook(self):
        response = self.client.get(reverse('gradebook'), {
            'school_class': self.school_class.pk,
            'term': self.term.pk,
        })
        self.assertEqual(response.status_code, 200)
        first_row = self.row_for(response, self.student)
        self.assertEqual(first_row['overall_average'], 85)
        self.assertEqual(first_row['cells'][1]['average'], 90)
        self.assertContains(response, '85.00%')

    def test_csv_export_contains_the_filtered_matrix(self):
        response = self.client.get(reverse('gradebook_export'), {
            'school_class': self.school_class.pk,
            'term': self.term.pk,
        })
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response['Content-Type'].startswith('text/csv'))
        rows = list(csv.reader(io.StringIO(response.content.decode('utf-8'))))
        self.assertEqual(rows[0], ['Learner', 'English', 'Mathematics', 'Overall', 'Position'])
        student_row = next(row for row in rows if row[0] == self.student.full_name)
        self.assertEqual(student_row[3], '85.00% (B)')
        self.assertEqual(student_row[4], '1')

    def test_gradebook_roles_and_empty_class(self):
        self.client.logout()
        response = self.client.get(reverse('gradebook'))
        self.assertEqual(response.status_code, 302)

        self.client.force_login(self.admin)
        response = self.client.get(reverse('gradebook'), {
            'school_class': self.school_class.pk,
        })
        self.assertEqual(response.status_code, 200)

        empty_class = SchoolClass.objects.create(name='Empty Class')
        response = self.client.get(reverse('gradebook'), {
            'school_class': empty_class.pk,
        })
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'No marks yet')


class StudentMarksTests(AcademicTestDataMixin, TestCase):
    def setUp(self):
        self.create_users()
        self.create_structure()
        self.second_student = self.create_second_student()
        self.english = Subject.objects.create(name='English', code='ENG')
        self.client.force_login(self.teacher)
        Mark.objects.create(
            student=self.student, subject=self.subject, school_class=self.school_class,
            term=self.term, assessment_name='Midterm', score=18, max_score=20, grade='A',
        )
        Mark.objects.create(
            student=self.student, subject=self.english, school_class=self.school_class,
            term=self.term, assessment_name='Assignment', score=16, max_score=20, grade='B',
        )
        Mark.objects.create(
            student=self.second_student, subject=self.subject,
            school_class=self.school_class, term=self.term,
            assessment_name='Midterm', score=10, max_score=20, grade='F',
        )

    def test_roster_lists_each_learner_with_a_check_link(self):
        response = self.client.get(reverse('student_marks'), {
            'school_class': self.school_class.pk, 'term': self.term.pk,
        })
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.student.full_name)
        self.assertContains(response, self.second_student.full_name)
        self.assertContains(response, 'Check Marks')

    def test_selected_learner_shows_assessment_breakdown(self):
        response = self.client.get(reverse('student_marks'), {
            'school_class': self.school_class.pk,
            'term': self.term.pk,
            'student': self.student.pk,
        })
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.context['cards']), 1)
        card = response.context['cards'][0]
        self.assertEqual(card['overall_average'], 85)
        self.assertEqual(card['position'], 1)
        self.assertContains(response, 'Midterm')
        self.assertContains(response, '18 / 20')
        self.assertContains(response, '85.00%')

    def test_teacher_sees_only_assigned_classes(self):
        other_teacher = User.objects.create_user(
            username='other-teacher', password='TestPass123!', role=User.Roles.TEACHER
        )
        other_class = SchoolClass.objects.create(
            name='Other Class', class_teacher=other_teacher
        )
        self.school_class.class_teacher = self.teacher
        self.school_class.save(update_fields=['class_teacher'])

        response = self.client.get(reverse('student_marks'))
        queryset = response.context['filter_form'].fields['school_class'].queryset
        self.assertIn(self.school_class, queryset)
        self.assertNotIn(other_class, queryset)

    def test_check_student_marks_requires_login(self):
        self.client.logout()
        response = self.client.get(reverse('student_marks'))
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse('login'), response.url)
