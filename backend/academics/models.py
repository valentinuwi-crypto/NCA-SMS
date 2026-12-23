from datetime import date
from decimal import Decimal

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models


GRADE_BANDS = (
    (Decimal('90'), 'A'),
    (Decimal('80'), 'B'),
    (Decimal('70'), 'C'),
    (Decimal('60'), 'D'),
    (Decimal('0'), 'F'),
)


def grade_for_percentage(percentage):
    """Return the letter grade for a percentage score (0-100)."""
    for threshold, grade in GRADE_BANDS:
        if percentage >= threshold:
            return grade
    return 'F'


class TimeStampedModel(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='%(class)s_created',
    )

    class Meta:
        abstract = True


class AcademicYear(TimeStampedModel):
    name = models.CharField(max_length=20, unique=True, help_text="Example: 2026 or 2026-2027")
    start_date = models.DateField(null=True, blank=True)
    end_date = models.DateField(null=True, blank=True)
    is_active = models.BooleanField(default=False)

    class Meta:
        ordering = ['-is_active', '-start_date', 'name']

    def __str__(self):
        return self.name

    def clean(self):
        if self.start_date and self.end_date and self.end_date < self.start_date:
            raise ValidationError('End date cannot be before start date.')

    def save(self, *args, **kwargs):
        if self.is_active:
            AcademicYear.objects.exclude(pk=self.pk).filter(is_active=True).update(is_active=False)
        super().save(*args, **kwargs)


class Term(TimeStampedModel):
    academic_year = models.ForeignKey(
        AcademicYear, on_delete=models.CASCADE, related_name='terms'
    )
    name = models.CharField(max_length=50, help_text="Example: Term 1")
    start_date = models.DateField(null=True, blank=True)
    end_date = models.DateField(null=True, blank=True)
    order = models.PositiveSmallIntegerField(default=1)
    is_active = models.BooleanField(default=False)

    class Meta:
        ordering = ['academic_year', 'order', 'name']
        constraints = [
            models.UniqueConstraint(
                fields=['academic_year', 'name'], name='unique_term_per_academic_year'
            )
        ]

    def __str__(self):
        return f"{self.name} - {self.academic_year.name}"

    def clean(self):
        if self.start_date and self.end_date and self.end_date < self.start_date:
            raise ValidationError('End date cannot be before start date.')

    def save(self, *args, **kwargs):
        if self.is_active:
            Term.objects.exclude(pk=self.pk).filter(is_active=True).update(is_active=False)
        super().save(*args, **kwargs)


class Subject(TimeStampedModel):
    name = models.CharField(max_length=120, unique=True)
    code = models.CharField(max_length=30, unique=True, blank=True, null=True)
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return self.name if not self.code else f"{self.name} ({self.code})"


class ClassSubject(TimeStampedModel):
    school_class = models.ForeignKey(
        'school.SchoolClass', on_delete=models.CASCADE, related_name='class_subjects'
    )
    subject = models.ForeignKey(Subject, on_delete=models.PROTECT, related_name='class_subjects')
    teacher = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        limit_choices_to={'role': 'TEACHER'},
        related_name='class_subject_assignments',
    )
    term = models.ForeignKey(
        Term, on_delete=models.SET_NULL, null=True, blank=True, related_name='class_subjects'
    )

    class Meta:
        ordering = ['school_class', 'subject', 'term']
        constraints = [
            models.UniqueConstraint(
                fields=['school_class', 'subject', 'term'],
                name='unique_subject_per_class_term',
            )
        ]

    def __str__(self):
        suffix = f" - {self.term.name}" if self.term else ''
        return f"{self.school_class.name}: {self.subject.name}{suffix}"


class Note(TimeStampedModel):
    title = models.CharField(max_length=200)
    subject = models.ForeignKey(
        Subject, on_delete=models.SET_NULL, null=True, blank=True, related_name='notes'
    )
    description = models.TextField(blank=True)
    resource_url = models.URLField(blank=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.title} ({self.subject.name if self.subject else 'General'})"


class Exam(TimeStampedModel):
    class Status(models.TextChoices):
        DRAFT = 'DRAFT', 'Draft'
        SCHEDULED = 'SCHEDULED', 'Scheduled'
        COMPLETED = 'COMPLETED', 'Completed'

    title = models.CharField(max_length=200)
    subject = models.ForeignKey(
        Subject, on_delete=models.SET_NULL, null=True, blank=True, related_name='exams'
    )
    school_class = models.ForeignKey(
        'school.SchoolClass',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='exams',
    )
    term = models.ForeignKey(
        Term, on_delete=models.SET_NULL, null=True, blank=True, related_name='exams'
    )
    exam_date = models.DateField(null=True, blank=True)
    duration_minutes = models.PositiveIntegerField(default=60)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.DRAFT)
    instructions = models.TextField(blank=True)

    class Meta:
        ordering = ['-exam_date', '-created_at']

    def __str__(self):
        return self.title


class Attendance(TimeStampedModel):
    class Status(models.TextChoices):
        PRESENT = 'PRESENT', 'Present'
        ABSENT = 'ABSENT', 'Absent'
        LATE = 'LATE', 'Late'
        EXCUSED = 'EXCUSED', 'Excused'

    school_class = models.ForeignKey(
        'school.SchoolClass', on_delete=models.PROTECT, related_name='attendance_records'
    )
    student = models.ForeignKey(
        'school.Student', on_delete=models.PROTECT, related_name='attendance_records'
    )
    term = models.ForeignKey(
        Term, on_delete=models.SET_NULL, null=True, blank=True, related_name='attendance_records'
    )
    date = models.DateField(default=date.today)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PRESENT)
    remarks = models.CharField(max_length=255, blank=True)

    class Meta:
        ordering = ['-date', 'student__last_name', 'student__first_name']
        constraints = [
            models.UniqueConstraint(
                fields=['student', 'date'], name='unique_student_attendance_date'
            )
        ]

    def __str__(self):
        return f"{self.student.full_name} - {self.date} ({self.status})"


class Mark(TimeStampedModel):
    student = models.ForeignKey('school.Student', on_delete=models.PROTECT, related_name='marks')
    subject = models.ForeignKey(Subject, on_delete=models.PROTECT, related_name='marks')
    school_class = models.ForeignKey(
        'school.SchoolClass',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='marks',
    )
    term = models.ForeignKey(
        Term, on_delete=models.SET_NULL, null=True, blank=True, related_name='marks'
    )
    assessment_name = models.CharField(max_length=150)
    score = models.DecimalField(max_digits=5, decimal_places=2)
    max_score = models.DecimalField(max_digits=5, decimal_places=2, default=100)
    grade = models.CharField(max_length=10, blank=True)
    remarks = models.CharField(max_length=255, blank=True)

    class Meta:
        ordering = ['-created_at']
        constraints = [
            models.UniqueConstraint(
                fields=['student', 'subject', 'term', 'assessment_name'],
                name='unique_mark_per_student_subject_term_assessment',
            )
        ]

    def __str__(self):
        return f"{self.student.full_name} - {self.assessment_name} ({self.score}/{self.max_score})"

    @property
    def percentage(self):
        if not self.max_score:
            return Decimal('0')
        return (self.score / self.max_score * 100).quantize(Decimal('0.01'))

    def clean(self):
        if self.score > self.max_score:
            raise ValidationError('Score cannot be greater than maximum score.')


class Payment(TimeStampedModel):
    class Status(models.TextChoices):
        PENDING = 'PENDING', 'Pending'
        PAID = 'PAID', 'Paid'
        PARTIAL = 'PARTIAL', 'Partial'
        OVERDUE = 'OVERDUE', 'Overdue'

    student = models.ForeignKey('school.Student', on_delete=models.PROTECT, related_name='payments')
    term = models.ForeignKey(
        Term, on_delete=models.SET_NULL, null=True, blank=True, related_name='payments'
    )
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    payment_date = models.DateField(null=True, blank=True)
    method = models.CharField(max_length=50, blank=True)
    reference = models.CharField(max_length=100, blank=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ['-payment_date', '-created_at']

    def __str__(self):
        return f"{self.student.full_name} - {self.amount} ({self.status})"


class Report(TimeStampedModel):
    class ReportType(models.TextChoices):
        ACADEMIC = 'ACADEMIC', 'Academic'
        ATTENDANCE = 'ATTENDANCE', 'Attendance'
        FINANCIAL = 'FINANCIAL', 'Financial'
        GENERAL = 'GENERAL', 'General'

    title = models.CharField(max_length=200)
    report_type = models.CharField(
        max_length=20, choices=ReportType.choices, default=ReportType.GENERAL
    )
    student = models.ForeignKey(
        'school.Student',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='reports',
    )
    school_class = models.ForeignKey(
        'school.SchoolClass',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='reports',
    )
    term = models.ForeignKey(
        Term, on_delete=models.SET_NULL, null=True, blank=True, related_name='reports'
    )
    period_start = models.DateField(null=True, blank=True)
    period_end = models.DateField(null=True, blank=True)
    summary = models.TextField()
    file_url = models.URLField(blank=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return self.title
