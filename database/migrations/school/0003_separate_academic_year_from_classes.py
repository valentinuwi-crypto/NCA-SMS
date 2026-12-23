import datetime

import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


def backfill_enrollments(apps, schema_editor):
    """Move the old class-year label onto dated learner placements."""
    SchoolClass = apps.get_model('school', 'SchoolClass')
    Student = apps.get_model('school', 'Student')
    Enrollment = apps.get_model('school', 'Enrollment')
    AcademicYear = apps.get_model('academics', 'AcademicYear')

    active_year = AcademicYear.objects.filter(is_active=True).order_by('id').first()
    cache = {}

    def resolve_year(label):
        if label in cache:
            return cache[label]
        match = AcademicYear.objects.filter(name=label).first() if label else None
        if match is None:
            match = active_year
        if match is None and label:
            match = AcademicYear.objects.create(name=label[:20], is_active=True)
        cache[label] = match
        return match

    for student in Student.objects.filter(
        school_class__isnull=False
    ).select_related('school_class').iterator():
        year = resolve_year(student.school_class.academic_year)
        if year is None:
            continue
        Enrollment.objects.get_or_create(
            student_id=student.pk,
            academic_year_id=year.pk,
            defaults={
                'school_class_id': student.school_class_id,
                'status': 'ACTIVE',
                'enrolled_on': student.admission_date or datetime.date.today(),
            },
        )


class Migration(migrations.Migration):

    dependencies = [
        ('school', '0002_seed_default_classes'),
        ('academics', '0003_unique_mark_assessment'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name='Enrollment',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('status', models.CharField(choices=[('ACTIVE', 'Active'), ('PROMOTED', 'Promoted'), ('REPEATED', 'Repeated'), ('TRANSFERRED', 'Transferred'), ('COMPLETED', 'Completed')], default='ACTIVE', max_length=20)),
                ('enrolled_on', models.DateField(default=datetime.date.today)),
                ('decision_date', models.DateField(blank=True, null=True)),
                ('notes', models.TextField(blank=True)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('created_by', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='enrollments_created', to=settings.AUTH_USER_MODEL)),
                ('academic_year', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='enrollments', to='academics.academicyear')),
                ('school_class', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='enrollments', to='school.schoolclass')),
                ('student', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='enrollments', to='school.student')),
            ],
            options={
                'ordering': ['-academic_year__name', 'student__last_name', 'student__first_name'],
                'constraints': [
                    models.UniqueConstraint(fields=['student', 'academic_year'], name='unique_enrollment_per_student_year'),
                ],
            },
        ),
        migrations.RunPython(backfill_enrollments, migrations.RunPython.noop),
        migrations.RemoveField(
            model_name='schoolclass',
            name='academic_year',
        ),
        migrations.AlterModelOptions(
            name='schoolclass',
            options={'ordering': ['grade_level', 'name']},
        ),
    ]
