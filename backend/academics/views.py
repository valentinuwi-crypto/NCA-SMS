import csv
from collections import defaultdict
from decimal import Decimal
from urllib.parse import urlencode

from django.contrib import messages
from django.http import HttpResponse
from django.shortcuts import redirect
from django.urls import reverse, reverse_lazy
from django.views.generic import (
    CreateView,
    DeleteView,
    ListView,
    TemplateView,
    UpdateView,
    View,
)

from accounts.mixins import AdminRequiredMixin, TeacherOrAdminRequiredMixin
from school.models import Student
from .forms import (
    AcademicYearForm,
    AttendanceFilterForm,
    AttendanceForm,
    AttendanceRegisterForm,
    ClassSubjectForm,
    ExamForm,
    GradebookFilterForm,
    MarkForm,
    MarksFilterForm,
    MarksRegisterForm,
    NoteForm,
    ReportCardFilterForm,
    StudentMarksFilterForm,
    PaymentForm,
    ReportForm,
    SubjectForm,
    TermForm,
)
from .models import (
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
    grade_for_percentage,
)


def get_term_for_date(date_value):
    """Return the term covering a date, falling back to the active term."""
    return (
        Term.objects.filter(start_date__lte=date_value, end_date__gte=date_value)
        .order_by('-is_active', '-end_date')
        .first()
        or Term.objects.filter(is_active=True).first()
    )


def build_gradebook(school_class, term=None):
    """Return (students, subjects, rows) for a class, optionally scoped to a term."""
    marks_query = Mark.objects.filter(
        student__school_class=school_class
    ).select_related('student', 'subject', 'term')
    if term:
        marks_query = marks_query.filter(term=term)
    marks = list(marks_query)
    students = list(Student.objects.filter(school_class=school_class))

    subject_ids = {mark.subject_id for mark in marks}
    if subject_ids:
        subjects = list(Subject.objects.filter(pk__in=subject_ids))
    else:
        assignments = ClassSubject.objects.filter(school_class=school_class)
        if term and assignments.filter(term=term).exists():
            assignments = assignments.filter(term=term)
        subjects = list(
            Subject.objects.filter(pk__in=assignments.values_list('subject_id', flat=True))
        )

    totals = defaultdict(lambda: defaultdict(lambda: [Decimal('0'), Decimal('0'), 0]))
    student_totals = defaultdict(lambda: [Decimal('0'), Decimal('0')])
    for mark in marks:
        cell = totals[mark.student_id][mark.subject_id]
        cell[0] += mark.score
        cell[1] += mark.max_score
        cell[2] += 1
        student_totals[mark.student_id][0] += mark.score
        student_totals[mark.student_id][1] += mark.max_score

    ranked = []
    for student_id, (score_total, max_total) in student_totals.items():
        if max_total:
            average = (score_total / max_total * 100).quantize(Decimal('0.01'))
            ranked.append((average, student_id))
    ranked.sort(reverse=True)
    positions = {student_id: index for index, (_, student_id) in enumerate(ranked, start=1)}

    rows = []
    for student in students:
        cells = []
        for subject in subjects:
            score_total, max_total, count = totals[student.pk][subject.pk]
            average = (
                (score_total / max_total * 100).quantize(Decimal('0.01'))
                if max_total else None
            )
            cells.append({
                'subject': subject,
                'average': average,
                'grade': grade_for_percentage(average) if average is not None else None,
                'count': count,
            })
        overall = next((avg for avg, sid in ranked if sid == student.pk), None)
        rows.append({
            'student': student,
            'cells': cells,
            'overall_average': overall,
            'overall_grade': grade_for_percentage(overall) if overall is not None else None,
            'position': positions.get(student.pk),
        })
    return students, subjects, rows


def build_report_card(student, term, marks, class_ranking):
    """Build the printable card data for one learner in one term."""

    student_marks = [mark for mark in marks if mark.student_id == student.pk]
    grouped = defaultdict(list)
    for mark in student_marks:
        grouped[mark.subject].append(mark)

    subject_rows = []
    for subject_obj, subject_marks in sorted(grouped.items(), key=lambda item: item[0].name):
        score_total = sum((mark.score for mark in subject_marks), Decimal('0'))
        max_total = sum((mark.max_score for mark in subject_marks), Decimal('0'))
        average = (
            (score_total / max_total * 100).quantize(Decimal('0.01'))
            if max_total else Decimal('0')
        )
        subject_rows.append({
            'subject': subject_obj,
            'marks': subject_marks,
            'average': average,
            'grade': grade_for_percentage(average),
        })

    score_total = sum((mark.score for mark in student_marks), Decimal('0'))
    max_total = sum((mark.max_score for mark in student_marks), Decimal('0'))
    overall_average = (
        (score_total / max_total * 100).quantize(Decimal('0.01')) if max_total else None
    )

    attendance_records = list(
        Attendance.objects.filter(student=student, term=term)
        .values_list('status', flat=True)
    )
    attendance_summary = {
        status: attendance_records.count(status)
        for status, _ in Attendance.Status.choices
    }
    attendance_summary['total'] = len(attendance_records)
    attendance_summary['present_rate'] = (
        (Decimal(attendance_summary['PRESENT']) / len(attendance_records) * 100)
        .quantize(Decimal('0.01'))
        if attendance_records else Decimal('0')
    )

    position = next(
        (row['position'] for row in class_ranking if row['student'].pk == student.pk),
        None,
    )
    return {
        'student': student,
        'subject_rows': subject_rows,
        'overall_average': overall_average,
        'overall_grade': grade_for_percentage(overall_average) if overall_average is not None else None,
        'attendance_summary': attendance_summary,
        'position': position,
    }


class BaseFeatureMixin:
    model = None
    form_class = None
    feature_name = ''
    singular_name = ''
    feature_icon = ''
    list_url_name = ''
    template_name = 'academics/feature_list.html'
    object_context_name = 'items'

    def get_queryset(self):
        return super().get_queryset()

    def get_singular_name(self):
        if self.singular_name:
            return self.singular_name
        if self.feature_name == 'Attendance':
            return 'Attendance'
        return self.feature_name.rstrip('s')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['feature_name'] = self.feature_name
        context['singular_name'] = self.get_singular_name()
        context['list_url_name'] = self.list_url_name
        context['create_url_name'] = f"{self.list_url_name.rsplit('_', 1)[0]}_create"
        context['update_url_base'] = f"{self.list_url_name.rsplit('_', 1)[0]}_update"
        context['delete_url_base'] = f"{self.list_url_name.rsplit('_', 1)[0]}_delete"
        context['breadcrumbs'] = [('Dashboard', 'dashboard'), (self.feature_name, None)]
        context['can_manage'] = self.can_manage()
        context['empty_message'] = f"No {self.feature_name.lower()} records found yet."
        context['items'] = context.get('object_list', [])
        return context

    def can_manage(self):
        return True


class BaseCreateMixin(BaseFeatureMixin):
    template_name = 'academics/feature_form.html'

    def get_success_url(self):
        return reverse_lazy(self.list_url_name)

    def form_valid(self, form):
        if hasattr(form.instance, 'created_by') and not form.instance.created_by_id:
            form.instance.created_by = self.request.user
        messages.success(self.request, f"{self.get_singular_name()} saved successfully.")
        return super().form_valid(form)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['form_title'] = f"Add {self.get_singular_name()}"
        context['breadcrumbs'] = [
            ('Dashboard', 'dashboard'),
            (self.feature_name, self.list_url_name),
            ('Add', None),
        ]
        return context


class BaseUpdateMixin(BaseFeatureMixin):
    template_name = 'academics/feature_form.html'

    def get_success_url(self):
        return reverse_lazy(self.list_url_name)

    def form_valid(self, form):
        messages.success(self.request, f"{self.get_singular_name()} updated successfully.")
        return super().form_valid(form)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['form_title'] = f"Edit {self.get_singular_name()}"
        context['breadcrumbs'] = [
            ('Dashboard', 'dashboard'),
            (self.feature_name, self.list_url_name),
            ('Edit', None),
        ]
        return context


class BaseDeleteMixin(BaseFeatureMixin):
    template_name = 'academics/feature_confirm_delete.html'

    def get_success_url(self):
        return reverse_lazy(self.list_url_name)

    def form_valid(self, form):
        messages.success(self.request, f"{self.get_singular_name()} deleted successfully.")
        return super().form_valid(form)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['breadcrumbs'] = [
            ('Dashboard', 'dashboard'),
            (self.feature_name, self.list_url_name),
            ('Delete', None),
        ]
        return context


# Academic structure
class AcademicYearListView(AdminRequiredMixin, BaseFeatureMixin, ListView):
    model = AcademicYear
    feature_name = 'Academic Years'
    list_url_name = 'academic_year_list'


class AcademicYearCreateView(AdminRequiredMixin, BaseCreateMixin, CreateView):
    model = AcademicYear
    form_class = AcademicYearForm
    feature_name = 'Academic Years'
    list_url_name = 'academic_year_list'


class AcademicYearUpdateView(AdminRequiredMixin, BaseUpdateMixin, UpdateView):
    model = AcademicYear
    form_class = AcademicYearForm
    feature_name = 'Academic Years'
    list_url_name = 'academic_year_list'


class AcademicYearDeleteView(AdminRequiredMixin, BaseDeleteMixin, DeleteView):
    model = AcademicYear
    feature_name = 'Academic Years'
    list_url_name = 'academic_year_list'


class TermListView(AdminRequiredMixin, BaseFeatureMixin, ListView):
    model = Term
    feature_name = 'Terms'
    list_url_name = 'term_list'


class TermCreateView(AdminRequiredMixin, BaseCreateMixin, CreateView):
    model = Term
    form_class = TermForm
    feature_name = 'Terms'
    list_url_name = 'term_list'


class TermUpdateView(AdminRequiredMixin, BaseUpdateMixin, UpdateView):
    model = Term
    form_class = TermForm
    feature_name = 'Terms'
    list_url_name = 'term_list'


class TermDeleteView(AdminRequiredMixin, BaseDeleteMixin, DeleteView):
    model = Term
    feature_name = 'Terms'
    list_url_name = 'term_list'


class SubjectListView(AdminRequiredMixin, BaseFeatureMixin, ListView):
    model = Subject
    feature_name = 'Subjects'
    list_url_name = 'subject_list'


class SubjectCreateView(AdminRequiredMixin, BaseCreateMixin, CreateView):
    model = Subject
    form_class = SubjectForm
    feature_name = 'Subjects'
    list_url_name = 'subject_list'


class SubjectUpdateView(AdminRequiredMixin, BaseUpdateMixin, UpdateView):
    model = Subject
    form_class = SubjectForm
    feature_name = 'Subjects'
    list_url_name = 'subject_list'


class SubjectDeleteView(AdminRequiredMixin, BaseDeleteMixin, DeleteView):
    model = Subject
    feature_name = 'Subjects'
    list_url_name = 'subject_list'


class ClassSubjectListView(AdminRequiredMixin, BaseFeatureMixin, ListView):
    model = ClassSubject
    feature_name = 'Class Subjects'
    list_url_name = 'class_subject_list'


class ClassSubjectCreateView(AdminRequiredMixin, BaseCreateMixin, CreateView):
    model = ClassSubject
    form_class = ClassSubjectForm
    feature_name = 'Class Subjects'
    list_url_name = 'class_subject_list'


class ClassSubjectUpdateView(AdminRequiredMixin, BaseUpdateMixin, UpdateView):
    model = ClassSubject
    form_class = ClassSubjectForm
    feature_name = 'Class Subjects'
    list_url_name = 'class_subject_list'


class ClassSubjectDeleteView(AdminRequiredMixin, BaseDeleteMixin, DeleteView):
    model = ClassSubject
    feature_name = 'Class Subjects'
    list_url_name = 'class_subject_list'


# Notes
class NoteListView(TeacherOrAdminRequiredMixin, BaseFeatureMixin, ListView):
    model = Note
    feature_name = 'Notes'
    list_url_name = 'note_list'


class NoteCreateView(TeacherOrAdminRequiredMixin, BaseCreateMixin, CreateView):
    model = Note
    form_class = NoteForm
    feature_name = 'Notes'
    list_url_name = 'note_list'


class NoteUpdateView(TeacherOrAdminRequiredMixin, BaseUpdateMixin, UpdateView):
    model = Note
    form_class = NoteForm
    feature_name = 'Notes'
    list_url_name = 'note_list'


class NoteDeleteView(TeacherOrAdminRequiredMixin, BaseDeleteMixin, DeleteView):
    model = Note
    feature_name = 'Notes'
    list_url_name = 'note_list'


# Exams
class ExamListView(TeacherOrAdminRequiredMixin, BaseFeatureMixin, ListView):
    model = Exam
    feature_name = 'Exams'
    list_url_name = 'exam_list'


class ExamCreateView(TeacherOrAdminRequiredMixin, BaseCreateMixin, CreateView):
    model = Exam
    form_class = ExamForm
    feature_name = 'Exams'
    list_url_name = 'exam_list'


class ExamUpdateView(TeacherOrAdminRequiredMixin, BaseUpdateMixin, UpdateView):
    model = Exam
    form_class = ExamForm
    feature_name = 'Exams'
    list_url_name = 'exam_list'


class ExamDeleteView(TeacherOrAdminRequiredMixin, BaseDeleteMixin, DeleteView):
    model = Exam
    feature_name = 'Exams'
    list_url_name = 'exam_list'


# Attendance
class AttendanceRegisterView(TeacherOrAdminRequiredMixin, TemplateView):
    template_name = 'academics/attendance_register.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        filter_form = kwargs.get('filter_form') or AttendanceFilterForm(
            self.request.GET or None, user=self.request.user
        )
        register_form = kwargs.get('register_form')
        school_class = None
        selected_date = None
        students = []

        if filter_form.is_valid():
            school_class = filter_form.cleaned_data['school_class']
            selected_date = filter_form.cleaned_data['date']
            students = list(
                Student.objects.filter(school_class=school_class).select_related('father', 'mother')
            )
            if register_form is None and students:
                existing = {
                    row.student_id: row
                    for row in Attendance.objects.filter(date=selected_date, student__in=students)
                }
                initial = {}
                for student in students:
                    record = existing.get(student.pk)
                    initial[f'status_{student.pk}'] = (
                        record.status if record else Attendance.Status.PRESENT
                    )
                    initial[f'remarks_{student.pk}'] = record.remarks if record else ''
                register_form = AttendanceRegisterForm(
                    initial=initial,
                    school_class=school_class,
                    date_value=selected_date,
                    students=students,
                )

        context.update({
            'filter_form': filter_form,
            'register_form': register_form,
            'school_class': school_class,
            'selected_date': selected_date,
            'students': students,
            'breadcrumbs': [
                ('Dashboard', 'dashboard'),
                ('Attendance', 'attendance_list'),
                ('Register', None),
            ],
        })
        return context

    def post(self, request, *args, **kwargs):
        filter_form = AttendanceFilterForm(request.POST, user=request.user)
        if not filter_form.is_valid():
            return self.render_to_response(self.get_context_data(filter_form=filter_form))

        school_class = filter_form.cleaned_data['school_class']
        selected_date = filter_form.cleaned_data['date']
        students = list(Student.objects.filter(school_class=school_class))
        if not students:
            messages.error(request, 'There are no learners in the selected class.')
            return redirect('attendance_register')

        register_form = AttendanceRegisterForm(
            request.POST,
            school_class=school_class,
            date_value=selected_date,
            students=students,
        )
        if register_form.is_valid():
            register_form.save(
                created_by=request.user,
                term=get_term_for_date(selected_date),
            )
            messages.success(
                request,
                f"Attendance saved for {students.__len__()} learner(s) in {school_class.name}.",
            )
            query = urlencode({
                'school_class': school_class.pk,
                'date': selected_date.isoformat(),
            })
            return redirect(f"{reverse('attendance_register')}?{query}")

        return self.render_to_response(
            self.get_context_data(
                filter_form=filter_form,
                register_form=register_form,
            )
        )


class AttendanceListView(TeacherOrAdminRequiredMixin, BaseFeatureMixin, ListView):
    model = Attendance
    feature_name = 'Attendance'
    singular_name = 'Attendance Record'
    list_url_name = 'attendance_list'


class AttendanceUpdateView(TeacherOrAdminRequiredMixin, BaseUpdateMixin, UpdateView):
    model = Attendance
    form_class = AttendanceForm
    feature_name = 'Attendance'
    singular_name = 'Attendance Record'
    list_url_name = 'attendance_list'


class AttendanceDeleteView(TeacherOrAdminRequiredMixin, BaseDeleteMixin, DeleteView):
    model = Attendance
    feature_name = 'Attendance'
    singular_name = 'Attendance Record'
    list_url_name = 'attendance_list'


# Marks
class MarkListView(TeacherOrAdminRequiredMixin, BaseFeatureMixin, ListView):
    model = Mark
    feature_name = 'Marks'
    list_url_name = 'mark_list'


class MarkCreateView(TeacherOrAdminRequiredMixin, BaseCreateMixin, CreateView):
    model = Mark
    form_class = MarkForm
    feature_name = 'Marks'
    list_url_name = 'mark_list'


class MarkUpdateView(TeacherOrAdminRequiredMixin, BaseUpdateMixin, UpdateView):
    model = Mark
    form_class = MarkForm
    feature_name = 'Marks'
    list_url_name = 'mark_list'


class MarkDeleteView(TeacherOrAdminRequiredMixin, BaseDeleteMixin, DeleteView):
    model = Mark
    feature_name = 'Marks'
    list_url_name = 'mark_list'


class MarksRegisterView(TeacherOrAdminRequiredMixin, TemplateView):
    """Enter one assessment for every learner in a class at once."""

    template_name = 'academics/marks_register.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        filter_form = kwargs.get('filter_form') or MarksFilterForm(
            self.request.GET or None, user=self.request.user
        )
        register_form = kwargs.get('register_form')
        school_class = subject = term = assessment_name = max_score = None
        students = []

        if filter_form.is_valid():
            school_class = filter_form.cleaned_data['school_class']
            subject = filter_form.cleaned_data['subject']
            term = filter_form.cleaned_data['term']
            assessment_name = filter_form.cleaned_data['assessment_name']
            max_score = filter_form.cleaned_data['max_score']
            students = list(Student.objects.filter(school_class=school_class))
            if register_form is None and students:
                register_form = MarksRegisterForm(
                    school_class=school_class,
                    subject=subject,
                    term=term,
                    assessment_name=assessment_name,
                    max_score=max_score,
                    students=students,
                )

        context.update({
            'filter_form': filter_form,
            'register_form': register_form,
            'school_class': school_class,
            'subject': subject,
            'term': term,
            'assessment_name': assessment_name,
            'max_score': max_score,
            'students': students,
            'breadcrumbs': [
                ('Dashboard', 'dashboard'),
                ('Marks', 'mark_list'),
                ('Bulk Entry', None),
            ],
        })
        return context

    def post(self, request, *args, **kwargs):
        filter_form = MarksFilterForm(request.POST, user=request.user)
        if not filter_form.is_valid():
            return self.render_to_response(self.get_context_data(filter_form=filter_form))

        school_class = filter_form.cleaned_data['school_class']
        subject = filter_form.cleaned_data['subject']
        term = filter_form.cleaned_data['term']
        assessment_name = filter_form.cleaned_data['assessment_name']
        max_score = filter_form.cleaned_data['max_score']
        students = list(Student.objects.filter(school_class=school_class))
        if not students:
            messages.error(request, 'There are no learners in the selected class.')
            return redirect('marks_register')

        register_form = MarksRegisterForm(
            request.POST,
            school_class=school_class,
            subject=subject,
            term=term,
            assessment_name=assessment_name,
            max_score=max_score,
            students=students,
        )
        if register_form.is_valid():
            saved = register_form.save(created_by=request.user)
            if saved:
                messages.success(
                    request,
                    f"Saved {saved} mark(s) for {subject.name} - {assessment_name} "
                    f"in {school_class.name}.",
                )
            else:
                messages.info(request, 'No scores were entered, so nothing was saved.')
            query = urlencode({
                'school_class': school_class.pk,
                'subject': subject.pk,
                'term': term.pk,
                'assessment_name': assessment_name,
                'max_score': max_score,
            })
            return redirect(f"{reverse('marks_register')}?{query}")

        return self.render_to_response(
            self.get_context_data(
                filter_form=filter_form,
                register_form=register_form,
            )
        )


class StudentMarksView(TeacherOrAdminRequiredMixin, TemplateView):
    """Check individual assessment marks for a learner in a class and term."""

    template_name = 'academics/student_marks.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        filter_form = StudentMarksFilterForm(
            self.request.GET or None, user=self.request.user
        )
        school_class = term = student = None
        students = []
        cards = []

        if filter_form.is_valid():
            school_class = filter_form.cleaned_data['school_class']
            term = filter_form.cleaned_data['term']
            student = filter_form.cleaned_data['student']
            students = list(Student.objects.filter(school_class=school_class))

            marks = list(
                Mark.objects.filter(
                    student__school_class=school_class, term=term
                ).select_related('student', 'subject')
            )
            totals = defaultdict(lambda: [Decimal('0'), Decimal('0')])
            for mark in marks:
                totals[mark.student_id][0] += mark.score
                totals[mark.student_id][1] += mark.max_score
            ranked = []
            for student_id, (score_total, max_total) in totals.items():
                if max_total:
                    ranked.append(
                        ((score_total / max_total * 100).quantize(Decimal('0.01')), student_id)
                    )
            ranked.sort(reverse=True)
            positions = {
                student_id: index
                for index, (_, student_id) in enumerate(ranked, start=1)
            }

            grouped = defaultdict(lambda: defaultdict(list))
            for mark in marks:
                grouped[mark.student_id][mark.subject].append(mark)

            selected = [student] if student else students
            for learner in selected:
                subject_rows = []
                for subject_obj, subject_marks in sorted(
                    grouped[learner.pk].items(), key=lambda item: item[0].name
                ):
                    score_total = sum((m.score for m in subject_marks), Decimal('0'))
                    max_total = sum((m.max_score for m in subject_marks), Decimal('0'))
                    average = (
                        (score_total / max_total * 100).quantize(Decimal('0.01'))
                        if max_total else None
                    )
                    subject_rows.append({
                        'subject': subject_obj,
                        'marks': subject_marks,
                        'average': average,
                        'grade': grade_for_percentage(average) if average is not None else None,
                    })
                overall = next((avg for avg, sid in ranked if sid == learner.pk), None)
                cards.append({
                    'student': learner,
                    'subject_rows': subject_rows,
                    'overall_average': overall,
                    'overall_grade': grade_for_percentage(overall) if overall is not None else None,
                    'position': positions.get(learner.pk),
                })

        context.update({
            'filter_form': filter_form,
            'school_class': school_class,
            'term': term,
            'student': student,
            'students': students,
            'cards': cards,
            'breadcrumbs': [
                ('Dashboard', 'dashboard'),
                ('Marks', 'mark_list'),
                ('Check Student Marks', None),
            ],
        })
        return context


class ReportCardView(TeacherOrAdminRequiredMixin, TemplateView):
    """Printable term report card; class roster is shown before choosing a learner."""

    template_name = 'academics/report_card.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        filter_form = ReportCardFilterForm(
            self.request.GET or None, user=self.request.user
        )
        school_class = term = student = None
        students = []
        cards = []
        selected_card = None
        subject_rows = []
        overall_average = None
        overall_grade = None
        attendance_summary = None
        class_ranking = []
        position = None
        generate_all = self.request.GET.get('all') == '1'

        if filter_form.is_valid():
            school_class = filter_form.cleaned_data['school_class']
            term = filter_form.cleaned_data['term']
            student = filter_form.cleaned_data['student']
            students = list(Student.objects.filter(school_class=school_class))

            marks = list(
                Mark.objects.filter(term=term, student__school_class=school_class)
                .select_related('student', 'subject')
            )

            totals = defaultdict(lambda: [Decimal('0'), Decimal('0')])
            for mark in marks:
                totals[mark.student_id][0] += mark.score
                totals[mark.student_id][1] += mark.max_score
            class_ranking = []
            for student_id, (score_total, max_total) in totals.items():
                if max_total:
                    average = (score_total / max_total * 100).quantize(Decimal('0.01'))
                    class_ranking.append((average, student_id))
            class_ranking.sort(reverse=True)
            student_by_id = {s.pk: s for s in students}
            class_ranking = [
                {
                    'position': index,
                    'student': student_by_id[student_id],
                    'average': average,
                    'grade': grade_for_percentage(average),
                }
                for index, (average, student_id) in enumerate(class_ranking, start=1)
                if student_id in student_by_id
            ]

            cards = [build_report_card(learner, term, marks, class_ranking) for learner in students]
            selected_card = next(
                (card for card in cards if card['student'].pk == student.pk),
                None,
            ) if student else None
            if selected_card:
                subject_rows = selected_card['subject_rows']
                overall_average = selected_card['overall_average']
                overall_grade = selected_card['overall_grade']
                attendance_summary = selected_card['attendance_summary']
                position = selected_card['position']

        context.update({
            'filter_form': filter_form,
            'school_class': school_class,
            'term': term,
            'student': student,
            'students': students,
            'cards': cards,
            'selected_card': selected_card,
            'generate_all': generate_all,
            'subject_rows': subject_rows,
            'overall_average': overall_average,
            'overall_grade': overall_grade,
            'attendance_summary': attendance_summary,
            'class_ranking': class_ranking,
            'position': position,
            'breadcrumbs': [
                ('Dashboard', 'dashboard'),
                ('Marks', 'mark_list'),
                ('Report Cards', None),
            ],
        })
        return context


class GradebookView(TeacherOrAdminRequiredMixin, TemplateView):
    """Class-wide mark matrix across subjects and optionally one term."""

    template_name = 'academics/gradebook.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        filter_form = GradebookFilterForm(
            self.request.GET or None, user=self.request.user
        )
        school_class = term = None
        students, subjects, rows = [], [], []

        if filter_form.is_valid():
            school_class = filter_form.cleaned_data['school_class']
            term = filter_form.cleaned_data['term']
            students, subjects, rows = build_gradebook(school_class, term)

        export_query = urlencode({
            'school_class': school_class.pk if school_class else '',
            'term': term.pk if term else '',
        })
        context.update({
            'filter_form': filter_form,
            'school_class': school_class,
            'term': term,
            'students': students,
            'subjects': subjects,
            'rows': rows,
            'export_url': f"{reverse('gradebook_export')}?{export_query}",
            'breadcrumbs': [
                ('Dashboard', 'dashboard'),
                ('Marks', 'mark_list'),
                ('Gradebook', None),
            ],
        })
        return context


class GradebookExportView(TeacherOrAdminRequiredMixin, View):
    """Download the filtered gradebook as CSV."""

    def get(self, request, *args, **kwargs):
        filter_form = GradebookFilterForm(request.GET, user=request.user)
        if not filter_form.is_valid():
            return redirect('gradebook')

        school_class = filter_form.cleaned_data['school_class']
        term = filter_form.cleaned_data['term']
        students, subjects, rows = build_gradebook(school_class, term)

        response = HttpResponse(content_type='text/csv; charset=utf-8')
        response['Content-Disposition'] = (
            f'attachment; filename="gradebook_{school_class.pk}.csv"'
        )
        writer = csv.writer(response)
        writer.writerow(
            ['Learner'] + [subject.name for subject in subjects] + ['Overall', 'Position']
        )
        for row in rows:
            record = [row['student'].full_name]
            for cell in row['cells']:
                record.append(
                    f"{cell['average']:.2f}% ({cell['grade']})"
                    if cell['average'] is not None else '-'
                )
            record.append(
                f"{row['overall_average']:.2f}% ({row['overall_grade']})"
                if row['overall_average'] is not None else '-'
            )
            record.append(row['position'] or '-')
            writer.writerow(record)
        return response


# Payments (Admin only)
class PaymentListView(AdminRequiredMixin, BaseFeatureMixin, ListView):
    model = Payment
    feature_name = 'Payments'
    list_url_name = 'payment_list'


class PaymentCreateView(AdminRequiredMixin, BaseCreateMixin, CreateView):
    model = Payment
    form_class = PaymentForm
    feature_name = 'Payments'
    list_url_name = 'payment_list'


class PaymentUpdateView(AdminRequiredMixin, BaseUpdateMixin, UpdateView):
    model = Payment
    form_class = PaymentForm
    feature_name = 'Payments'
    list_url_name = 'payment_list'


class PaymentDeleteView(AdminRequiredMixin, BaseDeleteMixin, DeleteView):
    model = Payment
    feature_name = 'Payments'
    list_url_name = 'payment_list'


# Reports (Teacher/Admin)
class ReportListView(TeacherOrAdminRequiredMixin, BaseFeatureMixin, ListView):
    model = Report
    feature_name = 'Reports'
    list_url_name = 'report_list'


class ReportCreateView(TeacherOrAdminRequiredMixin, BaseCreateMixin, CreateView):
    model = Report
    form_class = ReportForm
    feature_name = 'Reports'
    list_url_name = 'report_list'


class ReportUpdateView(TeacherOrAdminRequiredMixin, BaseUpdateMixin, UpdateView):
    model = Report
    form_class = ReportForm
    feature_name = 'Reports'
    list_url_name = 'report_list'


class ReportDeleteView(TeacherOrAdminRequiredMixin, BaseDeleteMixin, DeleteView):
    model = Report
    feature_name = 'Reports'
    list_url_name = 'report_list'
