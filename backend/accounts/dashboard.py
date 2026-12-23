"""Dashboard analytics shared by the admin and teacher dashboards.

The numbers are computed from the live ORM so the dashboard changes as soon as
users register learners, record attendance, enter marks, and create reports.
Charts are rendered with CSS from these plain data structures, so the project
does not need a JavaScript charting dependency or an internet connection.
"""

from collections import Counter
from decimal import Decimal

from django.db.models import Count, Q, Sum
from django.utils import timezone

CHART_COLORS = [
    '#2563eb', '#7c3aed', '#0891b2', '#059669', '#d97706',
    '#dc2626', '#4f46e5', '#db2777', '#0f766e', '#65a30d',
]


def _chart_items(counts, labels=None, colors=None, order=None, limit=None, scale='total'):
    """Return chart-ready items with percentages for donut/bar rendering."""

    colors = colors or CHART_COLORS
    if not counts:
        return []

    if order:
        keys = [key for key in order if counts.get(key)]
        keys += [key for key in counts if key not in keys and counts.get(key)]
    elif limit:
        keys = [key for key, _ in Counter(counts).most_common(limit)]
    else:
        keys = list(counts)

    values = [counts[key] for key in keys if counts.get(key)]
    total = sum(values)
    maximum = max(values, default=0)

    items = []
    for index, key in enumerate(keys):
        value = counts.get(key, 0)
        if not value:
            continue
        if scale == 'max' and maximum:
            percent = round(value / maximum * 100)
        elif total:
            percent = round(value / total * 100)
        else:
            percent = 0
        items.append({
            'label': labels.get(key, str(key)) if labels else str(key),
            'value': value,
            'percent': percent,
            'color': colors[index % len(colors)],
        })
    return items


def _donut_style(items):
    """Build a conic-gradient background from chart items."""

    if not items:
        return 'conic-gradient(#e5e7eb 0% 100%)'

    total = sum(item['value'] for item in items)
    if not total:
        return 'conic-gradient(#e5e7eb 0% 100%)'

    stops = []
    start = 0
    for index, item in enumerate(items):
        end = start + (item['value'] / total * 100)
        stops.append(f"{item['color']} {start:.2f}% {end:.2f}%")
        start = end
    return 'conic-gradient(' + ', '.join(stops) + ')'


def _as_percentage(score_total, max_total):
    if not max_total:
        return None
    return (Decimal(score_total) / Decimal(max_total) * 100).quantize(Decimal('0.1'))


def _grade_counts(marks):
    from academics.models import grade_for_percentage

    counts = Counter()
    for score, max_score in marks:
        percentage = _as_percentage(score, max_score)
        if percentage is not None:
            counts[grade_for_percentage(percentage)] += 1
    return counts


def _recent_activity(students, marks, attendance, payments, reports, enrollments):
    """Collect the newest record from each module into one activity feed."""

    sources = [
        ('Learner registered', 'student_list', students),
        ('Mark recorded', 'mark_list', marks),
        ('Attendance recorded', 'attendance_list', attendance),
        ('Payment recorded', 'payment_list', payments),
        ('Report created', 'report_list', reports),
        ('Placement updated', 'enrollment_list', enrollments),
    ]

    activity = []
    for label, url_name, queryset in sources:
        record = queryset.order_by('-created_at').first()
        if record is None:
            continue
        activity.append({
            'label': label,
            'title': (
                record.full_name if hasattr(record, 'full_name')
                else getattr(record, 'title', None)
                or getattr(record, 'assessment_name', None)
                or str(record)
            ),
            'when': record.created_at,
            'url_name': url_name,
        })

    activity.sort(key=lambda item: item['when'], reverse=True)
    return activity[:5]


def build_dashboard_context(user):
    """Return all dashboard data for an admin or teacher user."""

    from academics.models import (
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
    from school.models import Enrollment, SchoolClass, Student

    is_admin = bool(user.is_superuser or getattr(user, 'role', '') == 'ADMIN')
    today = timezone.localdate()

    current_year = AcademicYear.objects.filter(is_active=True).first()
    active_term = (
        Term.objects.filter(is_active=True).select_related('academic_year').first()
        or Term.objects.filter(academic_year=current_year).select_related(
            'academic_year'
        ).order_by('order', 'name').first()
        if current_year else None
    )

    classes = SchoolClass.objects.all()
    if not is_admin:
        classes = SchoolClass.objects.filter(
            Q(class_teacher=user) | Q(class_subjects__teacher=user)
        ).distinct()

    students = Student.objects.all() if is_admin else Student.objects.filter(
        Q(school_class__in=classes) | Q(enrollments__school_class__in=classes)
    ).distinct()

    enrollments = Enrollment.objects.all() if is_admin else Enrollment.objects.filter(
        school_class__in=classes
    )
    active_enrollments = enrollments.filter(status=Enrollment.Status.ACTIVE)
    year_enrollments = (
        enrollments.filter(academic_year=current_year)
        if current_year else Enrollment.objects.none()
    )

    class_subjects = ClassSubject.objects.all() if is_admin else ClassSubject.objects.filter(
        Q(school_class__in=classes) | Q(teacher=user)
    ).distinct()
    subject_ids = class_subjects.values_list('subject_id', flat=True)
    subjects = Subject.objects.filter(Q(is_active=True) | Q(pk__in=subject_ids)).distinct()

    notes = Note.objects.all()
    exams = Exam.objects.all() if is_admin else Exam.objects.filter(
        Q(school_class__in=classes) | Q(school_class__isnull=True)
    ).distinct()
    attendance = Attendance.objects.all() if is_admin else Attendance.objects.filter(
        school_class__in=classes
    )
    marks = Mark.objects.all() if is_admin else Mark.objects.filter(
        Q(school_class__in=classes) | Q(student__school_class__in=classes)
    ).distinct()
    reports = Report.objects.all() if is_admin else Report.objects.filter(
        Q(school_class__in=classes) | Q(student__school_class__in=classes)
    ).distinct()
    payments = Payment.objects.all() if is_admin else Payment.objects.none()

    attendance_counts = dict(
        attendance.values_list('status').annotate(total=Count('id'))
    )
    attendance_total = sum(attendance_counts.values())
    present_count = attendance_counts.get(Attendance.Status.PRESENT, 0)

    mark_totals = marks.aggregate(
        score_total=Sum('score'), max_total=Sum('max_score')
    )
    average_score = _as_percentage(
        mark_totals['score_total'] or 0, mark_totals['max_total'] or 0
    )

    payment_totals = payments.aggregate(
        total=Sum('amount'),
        paid=Sum('amount', filter=Q(status=Payment.Status.PAID)),
    ) if is_admin else {'total': None, 'paid': None}

    stats = {
        'classes': classes.count(),
        'students': students.count(),
        'active_enrollments': active_enrollments.count(),
        'class_teachers': classes.filter(class_teacher__isnull=False).count(),
        'subjects': subjects.count(),
        'class_subjects': class_subjects.count(),
        'notes': notes.count(),
        'exams': exams.count(),
        'attendance': attendance_total,
        'marks': marks.count(),
        'reports': reports.count(),
        'payments': payments.count(),
        'attendance_rate': round(present_count / attendance_total * 100) if attendance_total else None,
        'average_score': average_score,
        'payment_total': payment_totals['total'] or Decimal('0'),
        'paid_total': payment_totals['paid'] or Decimal('0'),
    }

    class_counts = dict(
        students.filter(school_class__isnull=False)
        .values_list('school_class__name')
        .annotate(total=Count('id'))
    )
    gender_counts = dict(students.values_list('gender').annotate(total=Count('id')))
    enrollment_counts = dict(
        year_enrollments.values_list('status').annotate(total=Count('id'))
    )
    grade_counts = _grade_counts(marks.values_list('score', 'max_score'))
    payment_counts = dict(
        payments.values_list('status').annotate(total=Count('id'))
    ) if is_admin else {}

    module_counts = {
        'Learners': stats['students'],
        'Notes': stats['notes'],
        'Exams': stats['exams'],
        'Attendance': stats['attendance'],
        'Marks': stats['marks'],
        'Reports': stats['reports'],
    }
    if is_admin:
        module_counts['Payments'] = stats['payments']

    gender_chart = _chart_items(
        gender_counts,
        labels=dict(Student.Gender.choices),
        colors=['#2563eb', '#db2777'],
        order=[choice[0] for choice in Student.Gender.choices],
    )
    attendance_chart = _chart_items(
        attendance_counts,
        labels=dict(Attendance.Status.choices),
        colors=['#059669', '#dc2626', '#d97706', '#64748b'],
        order=[choice[0] for choice in Attendance.Status.choices],
    )
    enrollment_chart = _chart_items(
        enrollment_counts,
        labels=dict(Enrollment.Status.choices),
        colors=['#059669', '#2563eb', '#d97706', '#7c3aed', '#64748b'],
        order=[choice[0] for choice in Enrollment.Status.choices],
    )
    grade_chart = _chart_items(
        grade_counts,
        colors=['#059669', '#2563eb', '#d97706', '#f97316', '#dc2626'],
        order=['A', 'B', 'C', 'D', 'F'],
    )
    payment_chart = _chart_items(
        payment_counts,
        labels=dict(Payment.Status.choices),
        colors=['#059669', '#d97706', '#2563eb', '#dc2626'],
        order=[choice[0] for choice in Payment.Status.choices],
    ) if is_admin else []
    class_chart = _chart_items(class_counts, limit=6, scale='max')
    module_chart = _chart_items(module_counts, scale='max')

    if is_admin:
        checklist = [
            {'label': 'Active academic year is set', 'done': bool(current_year), 'url_name': 'academic_year_list'},
            {'label': 'Active term is set', 'done': bool(active_term), 'url_name': 'term_list'},
            {'label': 'Class teacher assigned', 'done': stats['class_teachers'] > 0, 'url_name': 'class_list'},
            {'label': 'Subjects assigned to classes', 'done': stats['class_subjects'] > 0, 'url_name': 'class_subject_list'},
            {'label': 'Learners registered', 'done': stats['students'] > 0, 'url_name': 'registration'},
            {'label': 'Attendance recorded', 'done': stats['attendance'] > 0, 'url_name': 'attendance_register'},
            {'label': 'Marks entered', 'done': stats['marks'] > 0, 'url_name': 'marks_register'},
        ]
    else:
        checklist = [
            {'label': 'Your class has a teacher assigned', 'done': stats['class_teachers'] > 0, 'url_name': 'class_list'},
            {'label': 'Learners are registered', 'done': stats['students'] > 0, 'url_name': 'registration'},
            {'label': 'Attendance recorded', 'done': stats['attendance'] > 0, 'url_name': 'attendance_register'},
            {'label': 'Marks entered', 'done': stats['marks'] > 0, 'url_name': 'marks_register'},
        ]

    return {
        'is_admin': is_admin,
        'today': today,
        'current_year': current_year,
        'active_term': active_term,
        'stats': stats,
        'gender_chart': gender_chart,
        'gender_donut': _donut_style(gender_chart),
        'attendance_chart': attendance_chart,
        'enrollment_chart': enrollment_chart,
        'enrollment_total': sum(item['value'] for item in enrollment_chart),
        'enrollment_donut': _donut_style(enrollment_chart),
        'grade_chart': grade_chart,
        'payment_chart': payment_chart,
        'payment_total_count': sum(item['value'] for item in payment_chart),
        'payment_donut': _donut_style(payment_chart),
        'class_chart': class_chart,
        'module_chart': module_chart,
        'checklist': checklist,
        'activity': _recent_activity(
            students, marks, attendance, payments, reports, enrollments
        ),
    }
