from datetime import date

from django import forms

from academics.models import AcademicYear

from .models import Enrollment, SchoolClass, Parent, Student


class StyledFormMixin:
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            if isinstance(field.widget, forms.CheckboxInput):
                continue
            css = field.widget.attrs.get('class', '')
            field.widget.attrs['class'] = (css + ' form-control').strip()


class SchoolClassForm(StyledFormMixin, forms.ModelForm):
    class Meta:
        model = SchoolClass
        fields = ['name', 'grade_level', 'section', 'class_teacher', 'capacity']


class StudentForm(StyledFormMixin, forms.ModelForm):
    """Creates/updates a learner and manages father/mother records inline."""

    academic_year = forms.ModelChoiceField(
        queryset=AcademicYear.objects.all(),
        label='Academic year',
        help_text='The year this learner joins or continues in. Change it each year when promoting or repeating.',
    )
    father_name = forms.CharField(max_length=150, label="Father's full name")
    father_phone = forms.CharField(max_length=30, label="Father's phone number")
    father_id_number = forms.CharField(max_length=50, label="Father's ID number")
    mother_name = forms.CharField(max_length=150, label="Mother's full name")
    mother_phone = forms.CharField(max_length=30, label="Mother's phone number")
    mother_id_number = forms.CharField(max_length=50, label="Mother's ID number")

    class Meta:
        model = Student
        fields = [
            'first_name', 'last_name', 'gender', 'date_of_birth', 'school_class',
            'province', 'district', 'sector', 'cell', 'village', 'admission_date',
        ]
        widgets = {
            'date_of_birth': forms.DateInput(attrs={'type': 'date'}),
            'admission_date': forms.DateInput(attrs={'type': 'date'}),
        }

    def __init__(self, *args, created_by=None, **kwargs):
        self.created_by = created_by
        super().__init__(*args, **kwargs)

        # A learner must always belong to a class, even though the model allows
        # unassigned learners for historical/imported records.
        self.fields['school_class'].required = True
        self.fields['school_class'].help_text = 'Select the class this learner will join.'

        instance = getattr(self, 'instance', None)
        if not self.initial.get('academic_year'):
            enrollment = instance.current_enrollment if instance and instance.pk else None
            active_year_id = AcademicYear.objects.filter(
                is_active=True
            ).values_list('pk', flat=True).first()
            self.fields['academic_year'].initial = (
                enrollment.academic_year_id if enrollment else active_year_id
            )

        if instance and instance.pk:
            if instance.father:
                self.fields['father_name'].initial = instance.father.full_name
                self.fields['father_phone'].initial = instance.father.phone_number
                self.fields['father_id_number'].initial = instance.father.id_number
            if instance.mother:
                self.fields['mother_name'].initial = instance.mother.full_name
                self.fields['mother_phone'].initial = instance.mother.phone_number
                self.fields['mother_id_number'].initial = instance.mother.id_number

    def _sync_parent(self, relationship, name, phone, id_number):
        id_number = id_number.strip()
        parent, created = Parent.objects.get_or_create(
            id_number=id_number,
            defaults={
                'full_name': name.strip(),
                'relationship': relationship,
                'phone_number': phone.strip(),
                'created_by': self.created_by,
            },
        )
        if not created:
            parent.full_name = name.strip()
            parent.phone_number = phone.strip()
            parent.relationship = relationship
            parent.save()
        return parent

    def save(self, commit=True):
        student = super().save(commit=False)

        student.father = self._sync_parent(
            Parent.Relationship.FATHER,
            self.cleaned_data['father_name'],
            self.cleaned_data['father_phone'],
            self.cleaned_data['father_id_number'],
        )
        student.mother = self._sync_parent(
            Parent.Relationship.MOTHER,
            self.cleaned_data['mother_name'],
            self.cleaned_data['mother_phone'],
            self.cleaned_data['mother_id_number'],
        )

        if commit:
            student.save()
            self.save_m2m()
            self._sync_enrollment(student)
        return student

    def _sync_enrollment(self, student):
        """Record the learner's class for the selected academic year."""
        academic_year = self.cleaned_data.get('academic_year')
        school_class = student.school_class
        if not academic_year or not school_class:
            return

        enrollment = Enrollment.objects.filter(
            student=student, academic_year=academic_year
        ).first()
        if enrollment:
            enrollment.school_class = school_class
            enrollment.status = Enrollment.Status.ACTIVE
            enrollment.decision_date = None
            enrollment.save(
                update_fields=['school_class', 'status', 'decision_date', 'updated_at']
            )
        else:
            enrollment = Enrollment.objects.create(
                student=student,
                school_class=school_class,
                academic_year=academic_year,
                status=Enrollment.Status.ACTIVE,
                created_by=self.created_by,
            )

        # A learner only has one active placement at a time.
        Enrollment.objects.filter(
            student=student, status=Enrollment.Status.ACTIVE
        ).exclude(pk=enrollment.pk).update(
            status=Enrollment.Status.COMPLETED, decision_date=date.today()
        )


class EnrollmentForm(StyledFormMixin, forms.ModelForm):
    """Admin form for viewing/editing a learner's year-by-year placement."""

    class Meta:
        model = Enrollment
        fields = [
            'student', 'school_class', 'academic_year', 'status',
            'enrolled_on', 'decision_date', 'notes',
        ]
        widgets = {
            'enrolled_on': forms.DateInput(attrs={'type': 'date'}),
            'decision_date': forms.DateInput(attrs={'type': 'date'}),
            'notes': forms.Textarea(attrs={'rows': 3}),
        }

    def save(self, commit=True):
        enrollment = super().save(commit=False)
        if enrollment.status == Enrollment.Status.ACTIVE:
            enrollment.decision_date = None
        elif not enrollment.decision_date:
            enrollment.decision_date = date.today()
        if commit:
            enrollment.save()
            self.save_m2m()
            if enrollment.status == Enrollment.Status.ACTIVE:
                enrollment.student.school_class = enrollment.school_class
                enrollment.student.save(update_fields=['school_class'])
        return enrollment


class PromotionFilterForm(StyledFormMixin, forms.Form):
    """Choose the year to review and, optionally, the year learners move into."""

    academic_year = forms.ModelChoiceField(
        queryset=AcademicYear.objects.all(), label='Current academic year', required=False
    )
    next_academic_year = forms.ModelChoiceField(
        queryset=AcademicYear.objects.all(), label='Next academic year', required=False,
        help_text='Required when promoting or repeating a learner.',
    )
    school_class = forms.ModelChoiceField(
        queryset=SchoolClass.objects.all(), label='Class', required=False
    )
