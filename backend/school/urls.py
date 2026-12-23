from django.urls import path
from . import views

urlpatterns = [
    path('students/', views.StudentsHomeView.as_view(), name='students_home'),

    path('students/classes/', views.ClassListView.as_view(), name='class_list'),
    path('students/classes/create/', views.ClassCreateView.as_view(), name='class_create'),
    path('students/classes/<int:pk>/edit/', views.ClassUpdateView.as_view(), name='class_update'),
    path('students/classes/<int:pk>/delete/', views.ClassDeleteView.as_view(), name='class_delete'),

    path('students/enrollments/', views.EnrollmentListView.as_view(), name='enrollment_list'),
    path('students/enrollments/create/', views.EnrollmentCreateView.as_view(), name='enrollment_create'),
    path('students/enrollments/<int:pk>/edit/', views.EnrollmentUpdateView.as_view(), name='enrollment_update'),
    path('students/enrollments/<int:pk>/delete/', views.EnrollmentDeleteView.as_view(), name='enrollment_delete'),
    path('students/promotions/', views.PromotionDecisionView.as_view(), name='promotion_decisions'),

    path('students/learners/', views.StudentListView.as_view(), name='student_list'),
    path('students/learners/create/', views.StudentCreateView.as_view(), name='student_create'),
    path('students/learners/<int:pk>/edit/', views.StudentUpdateView.as_view(), name='student_update'),
    path('students/learners/<int:pk>/delete/', views.StudentDeleteView.as_view(), name='student_delete'),

    path('registration/', views.RegistrationView.as_view(), name='registration'),
    path('registrations/', views.RegistrationListView.as_view(), name='registration_list'),
]
