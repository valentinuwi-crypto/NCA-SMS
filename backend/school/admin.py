from django.contrib import admin
from .models import (
    Announcement, Enrollment, Parent, SchoolClass, SchoolProfile, Student,
)


@admin.register(SchoolClass)
class SchoolClassAdmin(admin.ModelAdmin):
    list_display = ('name', 'grade_level', 'section', 'class_teacher', 'capacity')
    list_filter = ('grade_level', 'section')
    search_fields = ('name', 'grade_level', 'section')


@admin.register(Enrollment)
class EnrollmentAdmin(admin.ModelAdmin):
    list_display = ('student', 'school_class', 'academic_year', 'status', 'decision_date')
    list_filter = ('academic_year', 'status', 'school_class')
    search_fields = ('student__first_name', 'student__last_name', 'school_class__name')


@admin.register(Parent)
class ParentAdmin(admin.ModelAdmin):
    list_display = ('full_name', 'relationship', 'phone_number', 'id_number')
    list_filter = ('relationship',)
    search_fields = ('full_name', 'phone_number', 'id_number')


@admin.register(Student)
class StudentAdmin(admin.ModelAdmin):
    list_display = ('first_name', 'last_name', 'gender', 'date_of_birth', 'school_class', 'province', 'district')
    list_filter = ('gender', 'school_class', 'province', 'district')
    search_fields = ('first_name', 'last_name', 'province', 'district', 'sector', 'cell', 'village')


@admin.register(SchoolProfile)
class SchoolProfileAdmin(admin.ModelAdmin):
    list_display = ('school_name', 'phone', 'email', 'updated_at')
    readonly_fields = ('updated_at',)

    def has_add_permission(self, request):
        return not SchoolProfile.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(Announcement)
class AnnouncementAdmin(admin.ModelAdmin):
    list_display = ('title', 'is_active', 'start_date', 'end_date', 'order')
    list_filter = ('is_active',)
    search_fields = ('title', 'message')
    list_editable = ('is_active', 'order')
