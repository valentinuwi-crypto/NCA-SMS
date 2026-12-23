from django.contrib import admin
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
)


@admin.register(AcademicYear)
class AcademicYearAdmin(admin.ModelAdmin):
    list_display = ('name', 'start_date', 'end_date', 'is_active')
    list_filter = ('is_active',)
    search_fields = ('name',)


@admin.register(Term)
class TermAdmin(admin.ModelAdmin):
    list_display = ('name', 'academic_year', 'start_date', 'end_date', 'order', 'is_active')
    list_filter = ('academic_year', 'is_active')
    search_fields = ('name', 'academic_year__name')


@admin.register(Subject)
class SubjectAdmin(admin.ModelAdmin):
    list_display = ('name', 'code', 'is_active')
    list_filter = ('is_active',)
    search_fields = ('name', 'code')


@admin.register(ClassSubject)
class ClassSubjectAdmin(admin.ModelAdmin):
    list_display = ('school_class', 'subject', 'teacher', 'term')
    list_filter = ('school_class', 'term', 'teacher')
    search_fields = ('school_class__name', 'subject__name')


@admin.register(Note)
class NoteAdmin(admin.ModelAdmin):
    list_display = ('title', 'subject', 'created_by', 'created_at')
    list_filter = ('subject',)
    search_fields = ('title', 'subject__name')


@admin.register(Exam)
class ExamAdmin(admin.ModelAdmin):
    list_display = ('title', 'subject', 'school_class', 'term', 'exam_date', 'status', 'created_by')
    list_filter = ('status', 'subject', 'school_class', 'term')
    search_fields = ('title', 'subject__name')


@admin.register(Attendance)
class AttendanceAdmin(admin.ModelAdmin):
    list_display = ('student', 'school_class', 'date', 'status', 'term', 'created_by')
    list_filter = ('status', 'school_class', 'term', 'date')
    search_fields = ('student__first_name', 'student__last_name', 'school_class__name')


@admin.register(Mark)
class MarkAdmin(admin.ModelAdmin):
    list_display = ('student', 'subject', 'school_class', 'term', 'assessment_name', 'score', 'max_score', 'grade')
    list_filter = ('subject', 'school_class', 'term')
    search_fields = ('student__first_name', 'student__last_name', 'subject__name', 'assessment_name')


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ('student', 'amount', 'term', 'status', 'payment_date', 'reference')
    list_filter = ('status', 'term', 'payment_date')
    search_fields = ('student__first_name', 'student__last_name', 'reference')


@admin.register(Report)
class ReportAdmin(admin.ModelAdmin):
    list_display = ('title', 'report_type', 'student', 'school_class', 'term', 'period_start', 'period_end')
    list_filter = ('report_type', 'school_class', 'term')
    search_fields = ('title', 'summary', 'student__first_name', 'student__last_name')
