from datetime import date
from urllib.parse import urlencode

from django.contrib import messages
from django.db.models import ProtectedError
from django.shortcuts import redirect
from django.urls import reverse, reverse_lazy
from django.views.generic import CreateView, DeleteView, ListView, TemplateView, UpdateView

from accounts.mixins import AdminRequiredMixin, TeacherOrAdminRequiredMixin
from academics.models import AcademicYear

from .forms import EnrollmentForm, PromotionFilterForm, SchoolClassForm, StudentForm
from .models import Enrollment, SchoolClass, Student


class SchoolContextMixin:
    section_title = ''
    singular_name = 'Record'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['section_title'] = self.section_title
        context['singular_name'] = self.singular_name
        context['breadcrumbs'] = [
            ('Dashboard', 'dashboard'),
            ('Students', 'students_home'),
            (self.section_title, None),
        ]
        return context


class SchoolListRedirectMixin:
    list_url_name = ''

    def get_success_url(self):
        return reverse_lazy(self.list_url_name)


class SchoolCreateMixin:
    def form_valid(self, form):
        if hasattr(form.instance, 'created_by') and not getattr(form.instance, 'created_by_id', None):
            form.instance.created_by = self.request.user
        messages.success(self.request, f'{self.singular_name} saved successfully.')
        return super().form_valid(form)


class SchoolUpdateMixin:
    def form_valid(self, form):
        messages.success(self.request, f'{self.singular_name} updated successfully.')
        return super().form_valid(form)


class SchoolDeleteMixin:
    def form_valid(self, form):
        messages.success(self.request, f'{self.singular_name} deleted successfully.')
        return super().form_valid(form)


class FormTitleMixin:
    action_label = ''

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['form_title'] = f"{self.action_label} {self.singular_name}".strip()
        return context


class StudentsHomeView(TeacherOrAdminRequiredMixin, TemplateView):
    template_name = 'school/students_home.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['breadcrumbs'] = [('Dashboard', 'dashboard'), ('Students', None)]
        return context


# Classes
class ClassListView(TeacherOrAdminRequiredMixin, SchoolContextMixin, ListView):
    model = SchoolClass
    template_name = 'school/class_list.html'
    section_title = 'Classes'
    singular_name = 'Class'
    list_url_name = 'class_list'
    context_object_name = 'classes'


class ClassCreateView(TeacherOrAdminRequiredMixin, SchoolContextMixin, FormTitleMixin, SchoolListRedirectMixin, SchoolCreateMixin, CreateView):
    model = SchoolClass
    form_class = SchoolClassForm
    template_name = 'school/class_form.html'
    section_title = 'Classes'
    singular_name = 'Class'
    list_url_name = 'class_list'
    action_label = 'Add'


class ClassUpdateView(TeacherOrAdminRequiredMixin, SchoolContextMixin, FormTitleMixin, SchoolListRedirectMixin, SchoolUpdateMixin, UpdateView):
    model = SchoolClass
    form_class = SchoolClassForm
    template_name = 'school/class_form.html'
    section_title = 'Classes'
    singular_name = 'Class'
    list_url_name = 'class_list'
    action_label = 'Edit'


class ClassDeleteView(TeacherOrAdminRequiredMixin, SchoolContextMixin, SchoolListRedirectMixin, SchoolDeleteMixin, DeleteView):
    model = SchoolClass
    template_name = 'school/class_confirm_delete.html'
    section_title = 'Classes'
    singular_name = 'Class'
    list_url_name = 'class_list'

    def form_valid(self, form):
        try:
            return super().form_valid(form)
        except ProtectedError:
            messages.error(
                self.request,
                'This class is referenced by attendance or learner placements and cannot be deleted.',
            )
            return redirect(self.get_success_url())


# Year-by-year class placements (promotion / repetition / history)
class EnrollmentListView(AdminRequiredMixin, SchoolContextMixin, ListView):
    model = Enrollment
    template_name = 'school/enrollment_list.html'
    section_title = 'Promotions & Repeats'
    singular_name = 'Placement'
    context_object_name = 'enrollments'
    queryset = Enrollment.objects.select_related(
        'student', 'school_class', 'academic_year'
    )

    def get_queryset(self):
        queryset = super().get_queryset()
        year_id = self.request.GET.get('academic_year')
        if year_id:
            queryset = queryset.filter(academic_year_id=year_id)
        status = self.request.GET.get('status')
        if status:
            queryset = queryset.filter(status=status)
        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['year_choices'] = AcademicYear.objects.all()
        context['status_choices'] = Enrollment.Status.choices
        context['selected_year'] = self.request.GET.get('academic_year', '')
        context['selected_status'] = self.request.GET.get('status', '')
        return context


class EnrollmentCreateView(AdminRequiredMixin, SchoolContextMixin, FormTitleMixin, SchoolListRedirectMixin, SchoolCreateMixin, CreateView):
    model = Enrollment
    form_class = EnrollmentForm
    template_name = 'school/enrollment_form.html'
    section_title = 'Promotions & Repeats'
    singular_name = 'Placement'
    list_url_name = 'enrollment_list'
    action_label = 'Add'


class EnrollmentUpdateView(AdminRequiredMixin, SchoolContextMixin, FormTitleMixin, SchoolListRedirectMixin, SchoolUpdateMixin, UpdateView):
    model = Enrollment
    form_class = EnrollmentForm
    template_name = 'school/enrollment_form.html'
    section_title = 'Promotions & Repeats'
    singular_name = 'Placement'
    list_url_name = 'enrollment_list'
    action_label = 'Edit'


class EnrollmentDeleteView(AdminRequiredMixin, SchoolContextMixin, SchoolListRedirectMixin, SchoolDeleteMixin, DeleteView):
    model = Enrollment
    template_name = 'school/enrollment_confirm_delete.html'
    section_title = 'Promotions & Repeats'
    singular_name = 'Placement'
    list_url_name = 'enrollment_list'


class PromotionDecisionView(AdminRequiredMixin, TemplateView):
    """End-of-year promotion / repetition decisions for a whole class."""

    template_name = 'school/promotion_decisions.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        filter_form = kwargs.get('filter_form')
        if filter_form is None:
            data = self.request.GET if self.request.GET else None
            filter_form = PromotionFilterForm(data)
            if not data:
                active_year = AcademicYear.objects.filter(is_active=True).first()
                if active_year:
                    filter_form.initial['academic_year'] = active_year.pk

        year = None
        school_class = None
        if filter_form.is_bound and filter_form.is_valid():
            year = filter_form.cleaned_data.get('academic_year')
            school_class = filter_form.cleaned_data.get('school_class')
        elif not filter_form.is_bound:
            year = AcademicYear.objects.filter(is_active=True).first()

        enrollments = Enrollment.objects.select_related(
            'student', 'school_class', 'academic_year'
        ).filter(status=Enrollment.Status.ACTIVE)
        if year:
            enrollments = enrollments.filter(academic_year=year)
        if school_class:
            enrollments = enrollments.filter(school_class=school_class)

        context.update({
            'breadcrumbs': [('Dashboard', 'dashboard'), ('Promotions & Repeats', None)],
            'filter_form': filter_form,
            'enrollments': enrollments.order_by(
                'school_class__name', 'student__last_name', 'student__first_name'
            ),
            'decision_choices': [
                ('', 'No change'),
                (Enrollment.Status.PROMOTED, 'Promote to class below'),
                (Enrollment.Status.REPEATED, 'Repeat the class'),
                (Enrollment.Status.TRANSFERRED, 'Transfer out'),
                (Enrollment.Status.COMPLETED, 'Complete the year'),
            ],
            'classes': SchoolClass.objects.all(),
        })
        return context

    def post(self, request, *args, **kwargs):
        form = PromotionFilterForm(request.POST)
        if not form.is_valid():
            return self.render_to_response(self.get_context_data(filter_form=form))

        current_year = form.cleaned_data.get('academic_year')
        next_year = form.cleaned_data.get('next_academic_year')
        if not current_year:
            messages.error(request, 'Select the current academic year first.')
            return redirect('promotion_decisions')

        processed = 0
        candidates = Enrollment.objects.filter(
            academic_year=current_year, status=Enrollment.Status.ACTIVE
        ).select_related('student')
        for enrollment in candidates:
            decision = request.POST.get(f'decision_{enrollment.pk}')
            if not decision:
                continue

            if decision in (Enrollment.Status.PROMOTED, Enrollment.Status.REPEATED) and not next_year:
                messages.error(
                    request,
                    f'Select a next academic year before promoting or repeating '
                    f'{enrollment.student.full_name}.',
                )
                continue

            target_class_id = request.POST.get(f'target_class_{enrollment.pk}')
            target_class = SchoolClass.objects.filter(pk=target_class_id).first()
            notes = request.POST.get(f'notes_{enrollment.pk}', '')

            enrollment.status = decision
            enrollment.decision_date = date.today()
            if notes:
                enrollment.notes = notes
            enrollment.save(update_fields=['status', 'decision_date', 'notes', 'updated_at'])

            if decision in (Enrollment.Status.PROMOTED, Enrollment.Status.REPEATED):
                new_class = target_class
                if decision == Enrollment.Status.REPEATED and not new_class:
                    new_class = enrollment.school_class
                if not new_class:
                    messages.error(
                        request, f'Choose a class for {enrollment.student.full_name}.'
                    )
                    continue

                Enrollment.objects.get_or_create(
                    student=enrollment.student,
                    academic_year=next_year,
                    defaults={
                        'school_class': new_class,
                        'status': Enrollment.Status.ACTIVE,
                        'created_by': request.user,
                    },
                )
                student = enrollment.student
                student.school_class = new_class
                student.save(update_fields=['school_class'])

            processed += 1

        if processed:
            messages.success(
                request, f'{processed} learner placement(s) updated successfully.'
            )
        else:
            messages.info(request, 'No decisions were selected.')

        params = {'academic_year': current_year.pk}
        if next_year:
            params['next_academic_year'] = next_year.pk
        if form.cleaned_data.get('school_class'):
            params['school_class'] = form.cleaned_data['school_class'].pk
        return redirect(f"{reverse('promotion_decisions')}?{urlencode(params)}")


# Learners
class StudentListView(TeacherOrAdminRequiredMixin, SchoolContextMixin, ListView):
    model = Student
    template_name = 'school/student_list.html'
    section_title = 'Learners'
    singular_name = 'Learner'
    list_url_name = 'student_list'
    context_object_name = 'students'


class StudentFormKwargsMixin:
    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['created_by'] = self.request.user
        return kwargs


class StudentCreateView(TeacherOrAdminRequiredMixin, SchoolContextMixin, FormTitleMixin, SchoolListRedirectMixin, SchoolCreateMixin, StudentFormKwargsMixin, CreateView):
    model = Student
    form_class = StudentForm
    template_name = 'school/student_form.html'
    section_title = 'Learners'
    singular_name = 'Learner'
    list_url_name = 'student_list'
    action_label = 'Add'


class StudentUpdateView(TeacherOrAdminRequiredMixin, SchoolContextMixin, FormTitleMixin, SchoolListRedirectMixin, SchoolUpdateMixin, StudentFormKwargsMixin, UpdateView):
    model = Student
    form_class = StudentForm
    template_name = 'school/student_form.html'
    section_title = 'Learners'
    singular_name = 'Learner'
    list_url_name = 'student_list'
    action_label = 'Edit'


class StudentDeleteView(TeacherOrAdminRequiredMixin, SchoolContextMixin, SchoolListRedirectMixin, SchoolDeleteMixin, DeleteView):
    model = Student
    template_name = 'school/student_confirm_delete.html'
    section_title = 'Learners'
    singular_name = 'Learner'
    list_url_name = 'student_list'


# Registration
class RegistrationView(TeacherOrAdminRequiredMixin, SchoolContextMixin, SchoolListRedirectMixin, SchoolCreateMixin, StudentFormKwargsMixin, CreateView):
    model = Student
    form_class = StudentForm
    template_name = 'school/registration.html'
    section_title = 'Registration'
    singular_name = 'Learner'
    list_url_name = 'student_list'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['breadcrumbs'] = [('Dashboard', 'dashboard'), ('Registration', None)]
        return context


class RegistrationListView(TeacherOrAdminRequiredMixin, SchoolContextMixin, ListView):
    """Table of completed registrations with class and parent details."""

    model = Student
    template_name = 'school/registration_list.html'
    section_title = 'Registration Records'
    singular_name = 'Registration'
    list_url_name = 'registration_list'
    context_object_name = 'students'
    queryset = Student.objects.select_related('school_class', 'father', 'mother')

