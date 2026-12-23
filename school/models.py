from datetime import date

from django.conf import settings
from django.db import models


class SchoolClass(models.Model):
    """A permanent class (e.g. Primary 6), independent of any academic year.

    Year-specific membership is recorded on Enrollment so a learner can be
    promoted, repeated, or revisited in a later year without renaming or
    recreating the class itself.
    """

    name = models.CharField(max_length=100, help_text="Example: Grade 7A")
    grade_level = models.CharField(max_length=50, blank=True, help_text="Example: Grade 7")
    section = models.CharField(max_length=50, blank=True, help_text="Example: A")
    class_teacher = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        limit_choices_to={'role': 'TEACHER'},
        related_name='classes_led',
    )
    capacity = models.PositiveIntegerField(default=40)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='classes_created'
    )

    class Meta:
        ordering = ['grade_level', 'name']

    def __str__(self):
        return self.name


class Parent(models.Model):
    class Relationship(models.TextChoices):
        FATHER = 'FATHER', 'Father'
        MOTHER = 'MOTHER', 'Mother'
        GUARDIAN = 'GUARDIAN', 'Guardian'

    full_name = models.CharField(max_length=150)
    relationship = models.CharField(max_length=20, choices=Relationship.choices, default=Relationship.FATHER)
    phone_number = models.CharField(max_length=30)
    id_number = models.CharField(max_length=50, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='parents_created'
    )

    class Meta:
        ordering = ['full_name']

    def __str__(self):
        return f"{self.full_name} ({self.get_relationship_display()})"


class Student(models.Model):
    class Gender(models.TextChoices):
        MALE = 'MALE', 'Male'
        FEMALE = 'FEMALE', 'Female'

    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    gender = models.CharField(max_length=10, choices=Gender.choices)
    date_of_birth = models.DateField()
    school_class = models.ForeignKey(
        SchoolClass, on_delete=models.SET_NULL, null=True, blank=True, related_name='students'
    )
    father = models.ForeignKey(
        Parent, on_delete=models.SET_NULL, null=True, blank=True, related_name='children_father'
    )
    mother = models.ForeignKey(
        Parent, on_delete=models.SET_NULL, null=True, blank=True, related_name='children_mother'
    )

    province = models.CharField(max_length=100)
    district = models.CharField(max_length=100)
    sector = models.CharField(max_length=100)
    cell = models.CharField(max_length=100)
    village = models.CharField(max_length=100)

    admission_date = models.DateField(default=date.today)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='students_created'
    )

    class Meta:
        ordering = ['last_name', 'first_name']

    def __str__(self):
        return self.full_name

    @property
    def full_name(self):
        return f"{self.first_name} {self.last_name}".strip()

    @property
    def address(self):
        return f"{self.village}, {self.cell}, {self.sector}, {self.district}, {self.province}"

    @property
    def current_enrollment(self):
        """The learner's active class placement, preferring the live academic year."""
        active = self.enrollments.filter(status=Enrollment.Status.ACTIVE)
        in_current_year = active.filter(academic_year__is_active=True).first()
        if in_current_year:
            return in_current_year
        return active.order_by('-academic_year__name').first()

    @property
    def current_class(self):
        enrollment = self.current_enrollment
        return enrollment.school_class if enrollment else self.school_class

    @property
    def current_academic_year(self):
        enrollment = self.current_enrollment
        return enrollment.academic_year if enrollment else None


class Enrollment(models.Model):
    """A learner's class placement for one academic year.

    Keeping this as a dated record is what makes promotion, repetition and
    historical lookup possible: the class itself never changes identity, and
    each year can be revisited with its own dates and decision.
    """

    class Status(models.TextChoices):
        ACTIVE = 'ACTIVE', 'Active'
        PROMOTED = 'PROMOTED', 'Promoted'
        REPEATED = 'REPEATED', 'Repeated'
        TRANSFERRED = 'TRANSFERRED', 'Transferred'
        COMPLETED = 'COMPLETED', 'Completed'

    student = models.ForeignKey(
        Student, on_delete=models.CASCADE, related_name='enrollments'
    )
    school_class = models.ForeignKey(
        SchoolClass, on_delete=models.PROTECT, related_name='enrollments'
    )
    academic_year = models.ForeignKey(
        'academics.AcademicYear', on_delete=models.PROTECT, related_name='enrollments'
    )
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.ACTIVE)
    enrolled_on = models.DateField(default=date.today)
    decision_date = models.DateField(null=True, blank=True)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='enrollments_created',
    )

    class Meta:
        ordering = ['-academic_year__name', 'student__last_name', 'student__first_name']
        constraints = [
            models.UniqueConstraint(
                fields=['student', 'academic_year'], name='unique_enrollment_per_student_year'
            )
        ]

    def __str__(self):
        return (
            f"{self.student.full_name} - {self.school_class.name} "
            f"({self.academic_year.name}, {self.get_status_display()})"
        )


class SchoolProfile(models.Model):
    """Contact details shown in the site header, footer and printed notices.

    Only one record is intended to exist. Edit it in Django Admin under
    "School contact details" instead of changing templates.
    """

    school_name = models.CharField(max_length=150, default='NCA School')
    tagline = models.CharField(max_length=200, blank=True)
    phone = models.CharField(max_length=50, blank=True)
    email = models.EmailField(blank=True)
    address = models.CharField(max_length=255, blank=True)
    website = models.URLField(blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'School contact details'
        verbose_name_plural = 'School contact details'

    def __str__(self):
        return self.school_name


class Announcement(models.Model):
    """A dated notice displayed in the site header.

    Use the date fields to schedule an announcement; leave them blank to show
    it until it is deactivated in Django Admin.
    """

    title = models.CharField(max_length=200)
    message = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    start_date = models.DateField(null=True, blank=True)
    end_date = models.DateField(null=True, blank=True)
    order = models.PositiveSmallIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['order', '-created_at']
        verbose_name = 'Announcement'
        verbose_name_plural = 'Announcements'

    def __str__(self):
        return self.title
