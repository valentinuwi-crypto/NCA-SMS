from django.urls import path
from . import views

urlpatterns = [
    path('academic-years/', views.AcademicYearListView.as_view(), name='academic_year_list'),
    path('academic-years/create/', views.AcademicYearCreateView.as_view(), name='academic_year_create'),
    path('academic-years/<int:pk>/edit/', views.AcademicYearUpdateView.as_view(), name='academic_year_update'),
    path('academic-years/<int:pk>/delete/', views.AcademicYearDeleteView.as_view(), name='academic_year_delete'),

    path('terms/', views.TermListView.as_view(), name='term_list'),
    path('terms/create/', views.TermCreateView.as_view(), name='term_create'),
    path('terms/<int:pk>/edit/', views.TermUpdateView.as_view(), name='term_update'),
    path('terms/<int:pk>/delete/', views.TermDeleteView.as_view(), name='term_delete'),

    path('subjects/', views.SubjectListView.as_view(), name='subject_list'),
    path('subjects/create/', views.SubjectCreateView.as_view(), name='subject_create'),
    path('subjects/<int:pk>/edit/', views.SubjectUpdateView.as_view(), name='subject_update'),
    path('subjects/<int:pk>/delete/', views.SubjectDeleteView.as_view(), name='subject_delete'),

    path('class-subjects/', views.ClassSubjectListView.as_view(), name='class_subject_list'),
    path('class-subjects/create/', views.ClassSubjectCreateView.as_view(), name='class_subject_create'),
    path('class-subjects/<int:pk>/edit/', views.ClassSubjectUpdateView.as_view(), name='class_subject_update'),
    path('class-subjects/<int:pk>/delete/', views.ClassSubjectDeleteView.as_view(), name='class_subject_delete'),

    path('notes/', views.NoteListView.as_view(), name='note_list'),
    path('notes/create/', views.NoteCreateView.as_view(), name='note_create'),
    path('notes/<int:pk>/edit/', views.NoteUpdateView.as_view(), name='note_update'),
    path('notes/<int:pk>/delete/', views.NoteDeleteView.as_view(), name='note_delete'),

    path('exams/', views.ExamListView.as_view(), name='exam_list'),
    path('exams/create/', views.ExamCreateView.as_view(), name='exam_create'),
    path('exams/<int:pk>/edit/', views.ExamUpdateView.as_view(), name='exam_update'),
    path('exams/<int:pk>/delete/', views.ExamDeleteView.as_view(), name='exam_delete'),

    path('attendance/', views.AttendanceListView.as_view(), name='attendance_list'),
    path('attendance/register/', views.AttendanceRegisterView.as_view(), name='attendance_register'),
    path('attendance/create/', views.AttendanceRegisterView.as_view(), name='attendance_create'),
    path('attendance/<int:pk>/edit/', views.AttendanceUpdateView.as_view(), name='attendance_update'),
    path('attendance/<int:pk>/delete/', views.AttendanceDeleteView.as_view(), name='attendance_delete'),

    path('marks/', views.MarkListView.as_view(), name='mark_list'),
    path('marks/student/', views.StudentMarksView.as_view(), name='student_marks'),
    path('marks/gradebook/', views.GradebookView.as_view(), name='gradebook'),
    path('marks/gradebook/export/', views.GradebookExportView.as_view(), name='gradebook_export'),
    path('marks/register/', views.MarksRegisterView.as_view(), name='marks_register'),
    path('marks/create/', views.MarkCreateView.as_view(), name='mark_create'),
    path('marks/<int:pk>/edit/', views.MarkUpdateView.as_view(), name='mark_update'),
    path('marks/<int:pk>/delete/', views.MarkDeleteView.as_view(), name='mark_delete'),

    path('payments/', views.PaymentListView.as_view(), name='payment_list'),
    path('payments/create/', views.PaymentCreateView.as_view(), name='payment_create'),
    path('payments/<int:pk>/edit/', views.PaymentUpdateView.as_view(), name='payment_update'),
    path('payments/<int:pk>/delete/', views.PaymentDeleteView.as_view(), name='payment_delete'),

    path('reports/', views.ReportListView.as_view(), name='report_list'),
    path('reports/card/', views.ReportCardView.as_view(), name='report_card'),
    path('reports/create/', views.ReportCreateView.as_view(), name='report_create'),
    path('reports/<int:pk>/edit/', views.ReportUpdateView.as_view(), name='report_update'),
    path('reports/<int:pk>/delete/', views.ReportDeleteView.as_view(), name='report_delete'),
]
