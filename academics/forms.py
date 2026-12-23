from django import forms
from django.db import transaction
from django.db.models import Q

from school.models import SchoolClass, Student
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


def classes_for_user(user):
    """Admins see all classes; teachers see the classes they teach or lead."""
    queryset = SchoolClass.objects.all()
    if (
        not user
        or not getattr(user, 'is_authenticated', False)
        or getattr(user, 'is_superuser', False)
        or getattr(user, 'role', None) == 'ADMIN'
    ):
        return queryset
    assigned = queryset.filter(
        Q(class_teacher=user) | Q(class_subjects__teacher=user)
    ).distinct()
    # If no assignment exists yet, keep the existing open access so a teacher
    # is never locked out of a class during setup.
    return assigned if assigned.exists() else queryset


class UserScopedClassFormMixin:
    """Limit the class dropdown to the current teacher's assigned classes."""

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        if 'school_class' in self.fields:
            self.fields['school_class'].queryset = classes_for_user(user)


class BaseStyledModelForm(forms.ModelForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            css = field.widget.attrs.get('class', '')
            if isinstance(field.widget, forms.CheckboxInput):
                continue
            field.widget.attrs['class'] = (css + ' form-control').strip()


class AcademicYearForm(BaseStyledModelForm):
    class Meta:
        model = AcademicYear
        fields = ['name', 'start_date', 'end_date', 'is_active']
        widgets = {
            'start_date': forms.DateInput(attrs={'type': 'date'}),
            'end_date': forms.DateInput(attrs={'type': 'date'}),
        }


class TermForm(BaseStyledModelForm):
    class Meta:
        model = Term
        fields = ['academic_year', 'name', 'start_date', 'end_date', 'order', 'is_active']
        widgets = {
            'start_date': forms.DateInput(attrs={'type': 'date'}),
            'end_date': forms.DateInput(attrs={'type': 'date'}),
        }


class SubjectForm(BaseStyledModelForm):
    class Meta:
        model = Subject
        fields = ['name', 'code', 'description', 'is_active']
        widgets = {'description': forms.Textarea(attrs={'rows': 3})}


class ClassSubjectForm(BaseStyledModelForm):
    class Meta:
        model = ClassSubject
        fields = ['school_class', 'subject', 'teacher', 'term']


class NoteForm(BaseStyledModelForm):
    class Meta:
        model = Note
        fields = ['title', 'subject', 'description', 'resource_url']
        widgets = {'description': forms.Textarea(attrs={'rows': 4})}


class ExamForm(BaseStyledModelForm):
    class Meta:
        model = Exam
        fields = [
            'title', 'subject', 'school_class', 'term', 'exam_date',
            'duration_minutes', 'status', 'instructions',
        ]
        widgets = {
            'exam_date': forms.DateInput(attrs={'type': 'date'}),
            'instructions': forms.Textarea(attrs={'rows': 4}),
        }


class AttendanceForm(BaseStyledModelForm):
    class Meta:
        model = Attendance
        fields = ['student', 'school_class', 'term', 'date', 'status', 'remarks']
        widgets = {'date': forms.DateInput(attrs={'type': 'date'})}


class MarkForm(BaseStyledModelForm):
    class Meta:
        model = Mark
        fields = [
            'student', 'subject', 'school_class', 'term', 'assessment_name',
            'score', 'max_score', 'grade', 'remarks',
        ]


class PaymentForm(BaseStyledModelForm):
    class Meta:
        model = Payment
        fields = [
            'student', 'term', 'amount', 'payment_date', 'method',
            'reference', 'status', 'notes',
        ]
        widgets = {
            'payment_date': forms.DateInput(attrs={'type': 'date'}),
            'notes': forms.Textarea(attrs={'rows': 3}),
        }


class ReportForm(BaseStyledModelForm):
    class Meta:
        model = Report
        fields = [
            'title', 'report_type', 'student', 'school_class', 'term',
            'period_start', 'period_end', 'summary', 'file_url',
        ]
        widgets = {
            'period_start': forms.DateInput(attrs={'type': 'date'}),
            'period_end': forms.DateInput(attrs={'type': 'date'}),
            'summary': forms.Textarea(attrs={'rows': 5}),
        }


class AttendanceFilterForm(UserScopedClassFormMixin, forms.Form):
    school_class = forms.ModelChoiceField(
        queryset=SchoolClass.objects.all(), label='Class', required=True
    )
    date = forms.DateField(
        label='Date', required=True, widget=forms.DateInput(attrs={'type': 'date'})
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs['class'] = 'form-control'


class AttendanceRegisterForm(forms.Form):
    """Bulk status form for every learner in one class on one date."""

    school_class = forms.ModelChoiceField(
        queryset=SchoolClass.objects.all(), widget=forms.HiddenInput(), required=True
    )
    date = forms.DateField(widget=forms.HiddenInput(), required=True)

    def __init__(self, *args, school_class=None, date_value=None, students=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.school_class = school_class
        self.students = list(students or [])

        if school_class:
            self.fields['school_class'].initial = school_class.pk
        if date_value:
            self.fields['date'].initial = date_value

        existing = {}
        if date_value and self.students:
            existing = {
                row.student_id: row
                for row in Attendance.objects.filter(date=date_value, student__in=self.students)
            }

        for student in self.students:
            record = existing.get(student.pk)
            status_field = forms.ChoiceField(
                choices=Attendance.Status.choices,
                label=student.full_name,
                required=True,
                initial=record.status if record else Attendance.Status.PRESENT,
            )
            remarks_field = forms.CharField(
                label=f"Remarks - {student.full_name}",
                required=False,
                max_length=255,
                initial=record.remarks if record else '',
            )
            self.fields[f'status_{student.pk}'] = status_field
            self.fields[f'remarks_{student.pk}'] = remarks_field

        for name, field in self.fields.items():
            if isinstance(field.widget, forms.HiddenInput):
                continue
            css = field.widget.attrs.get('class', '')
            field.widget.attrs['class'] = (css + ' form-control').strip()

    @property
    def rows(self):
        for student in self.students:
            yield {
                'student': student,
                'status': self[f'status_{student.pk}'],
                'remarks': self[f'remarks_{student.pk}'],
            }

    def save(self, created_by=None, term=None):
        date_value = self.cleaned_data['date']
        with transaction.atomic():
            for student in self.students:
                Attendance.objects.update_or_create(
                    student=student,
                    date=date_value,
                    defaults={
                        'school_class': self.school_class,
                        'term': term,
                        'status': self.cleaned_data[f'status_{student.pk}'],
                        'remarks': self.cleaned_data.get(f'remarks_{student.pk}', ''),
                        'created_by': created_by,
                    },
                )


class MarksFilterForm(UserScopedClassFormMixin, forms.Form):
    """Select the class, subject, term, and assessment for bulk mark entry."""

    school_class = forms.ModelChoiceField(
        queryset=SchoolClass.objects.all(), label='Class', required=True
    )
    subject = forms.ModelChoiceField(
        queryset=Subject.objects.all(), label='Subject', required=True
    )
    term = forms.ModelChoiceField(queryset=Term.objects.all(), label='Term', required=True)
    assessment_name = forms.CharField(
        label='Assessment', max_length=150, required=True,
        help_text='Example: Midterm Test or Assignment 1',
    )
    max_score = forms.DecimalField(
        label='Maximum score', max_digits=5, decimal_places=2, min_value=1,
        initial=100, required=True,
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        class_id = self.data.get('school_class') or (self.initial or {}).get('school_class')
        if class_id:
            assigned = Subject.objects.filter(
                class_subjects__school_class_id=class_id
            ).distinct()
            if assigned.exists():
                self.fields['subject'].queryset = assigned
        for field in self.fields.values():
            field.widget.attrs['class'] = 'form-control'


class MarksRegisterForm(forms.Form):
    """Bulk score form for every learner in a class for one assessment."""

    school_class = forms.ModelChoiceField(
        queryset=SchoolClass.objects.all(), widget=forms.HiddenInput(), required=True
    )
    subject = forms.ModelChoiceField(
        queryset=Subject.objects.all(), widget=forms.HiddenInput(), required=True
    )
    term = forms.ModelChoiceField(
        queryset=Term.objects.all(), widget=forms.HiddenInput(), required=True
    )
    assessment_name = forms.CharField(widget=forms.HiddenInput(), required=True)
    max_score = forms.DecimalField(widget=forms.HiddenInput(), required=True)

    def __init__(self, *args, school_class=None, subject=None, term=None,
                 assessment_name=None, max_score=None, students=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.school_class = school_class
        self.subject = subject
        self.term = term
        self.assessment_name = assessment_name
        self.max_score = max_score
        self.students = list(students or [])

        for name, value in {
            'school_class': school_class,
            'subject': subject,
            'term': term,
            'assessment_name': assessment_name,
            'max_score': max_score,
        }.items():
            if value is not None:
                self.fields[name].initial = getattr(value, 'pk', value)

        existing = {}
        if subject and term and assessment_name and self.students:
            existing = {
                mark.student_id: mark
                for mark in Mark.objects.filter(
                    subject=subject, term=term, assessment_name=assessment_name,
                    student__in=self.students,
                )
            }

        for student in self.students:
            mark = existing.get(student.pk)
            self.fields[f'score_{student.pk}'] = forms.DecimalField(
                label=student.full_name,
                max_digits=5, decimal_places=2, min_value=0, required=False,
                initial=mark.score if mark else None,
            )
            self.fields[f'remarks_{student.pk}'] = forms.CharField(
                label=f"Remarks - {student.full_name}",
                max_length=255, required=False,
                initial=mark.remarks if mark else '',
            )

        for name, field in self.fields.items():
            if isinstance(field.widget, forms.HiddenInput):
                continue
            field.widget.attrs['class'] = 'form-control'

    def clean(self):
        cleaned_data = super().clean()
        max_score = cleaned_data.get('max_score')
        for student in self.students:
            score = cleaned_data.get(f'score_{student.pk}')
            if score is not None and max_score is not None and score > max_score:
                self.add_error(
                    f'score_{student.pk}',
                    f'Score cannot be greater than the maximum score ({max_score}).',
                )
        return cleaned_data

    @property
    def rows(self):
        for student in self.students:
            yield {
                'student': student,
                'score': self[f'score_{student.pk}'],
                'remarks': self[f'remarks_{student.pk}'],
            }

    def save(self, created_by=None):
        saved = 0
        max_score = self.cleaned_data['max_score']
        with transaction.atomic():
            for student in self.students:
                score = self.cleaned_data.get(f'score_{student.pk}')
                if score is None:
                    continue
                percentage = score / max_score * 100
                Mark.objects.update_or_create(
                    student=student,
                    subject=self.subject,
                    term=self.term,
                    assessment_name=self.assessment_name,
                    defaults={
                        'school_class': self.school_class,
                        'score': score,
                        'max_score': max_score,
                        'grade': grade_for_percentage(percentage),
                        'remarks': self.cleaned_data.get(f'remarks_{student.pk}', ''),
                        'created_by': created_by,
                    },
                )
                saved += 1
        return saved


class ReportCardFilterForm(UserScopedClassFormMixin, forms.Form):
    """Select a class, term, and optionally one learner for a printable card."""

    school_class = forms.ModelChoiceField(
        queryset=SchoolClass.objects.all(), label='Class', required=True
    )
    term = forms.ModelChoiceField(queryset=Term.objects.all(), label='Term', required=True)
    student = forms.ModelChoiceField(
        queryset=Student.objects.all(), label='Learner (optional)', required=False
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        class_id = self.data.get('school_class') or (self.initial or {}).get('school_class')
        if class_id:
            self.fields['student'].queryset = Student.objects.filter(school_class_id=class_id)
        for field in self.fields.values():
            field.widget.attrs['class'] = 'form-control'


class StudentMarksFilterForm(UserScopedClassFormMixin, forms.Form):
    """Check a learner's individual assessment marks for one term."""

    school_class = forms.ModelChoiceField(
        queryset=SchoolClass.objects.all(), label='Class', required=True
    )
    term = forms.ModelChoiceField(queryset=Term.objects.all(), label='Term', required=True)
    student = forms.ModelChoiceField(
        queryset=Student.objects.all(), label='Learner (optional)', required=False
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        class_id = self.data.get('school_class') or (self.initial or {}).get('school_class')
        if class_id:
            self.fields['student'].queryset = Student.objects.filter(school_class_id=class_id)
        for field in self.fields.values():
            field.widget.attrs['class'] = 'form-control'


class GradebookFilterForm(UserScopedClassFormMixin, forms.Form):
    """Filter the class gradebook; leaving the term blank includes all terms."""

    school_class = forms.ModelChoiceField(
        queryset=SchoolClass.objects.all(), label='Class', required=True
    )
    term = forms.ModelChoiceField(
        queryset=Term.objects.all(), label='Term (optional)', required=False
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs['class'] = 'form-control'
