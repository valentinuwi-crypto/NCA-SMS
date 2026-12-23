from datetime import date

import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


def migrate_legacy_academic_data(apps, schema_editor):
    AcademicYear = apps.get_model('academics', 'AcademicYear')
    Term = apps.get_model('academics', 'Term')
    Subject = apps.get_model('academics', 'Subject')
    SchoolClass = apps.get_model('school', 'SchoolClass')
    Student = apps.get_model('school', 'Student')
    Attendance = apps.get_model('academics', 'Attendance')
    Exam = apps.get_model('academics', 'Exam')
    Mark = apps.get_model('academics', 'Mark')
    Note = apps.get_model('academics', 'Note')
    Payment = apps.get_model('academics', 'Payment')

    academic_year, _ = AcademicYear.objects.get_or_create(
        name='2026',
        defaults={
            'start_date': date(2026, 1, 1),
            'end_date': date(2026, 12, 31),
            'is_active': True,
        },
    )
    term, _ = Term.objects.get_or_create(
        academic_year=academic_year,
        name='Term 1',
        defaults={
            'start_date': date(2026, 1, 1),
            'end_date': date(2026, 4, 30),
            'order': 1,
            'is_active': True,
        },
    )

    def get_subject(raw_name):
        name = (raw_name or 'General').strip() or 'General'
        subject, _ = Subject.objects.get_or_create(
            name__iexact=name,
            defaults={'name': name, 'code': None, 'description': '', 'is_active': True},
        )
        return subject

    def get_class(raw_name):
        name = (raw_name or 'Unassigned').strip() or 'Unassigned'
        school_class, _ = SchoolClass.objects.get_or_create(
            name=name,
            defaults={
                'grade_level': '',
                'section': '',
                'academic_year': '2026',
                'capacity': 40,
            },
        )
        return school_class

    def get_student(raw_name, school_class):
        full_name = (raw_name or '').strip() or 'Unknown Learner'
        parts = full_name.split(None, 1)
        first_name = parts[0][:100]
        last_name = (parts[1] if len(parts) > 1 else '-')[:100]

        student = Student.objects.filter(
            first_name__iexact=first_name, last_name__iexact=last_name
        ).first()
        if student:
            if not student.school_class_id:
                student.school_class = school_class
                student.save(update_fields=['school_class'])
            return student

        return Student.objects.create(
            first_name=first_name,
            last_name=last_name,
            gender='MALE',
            date_of_birth=date(2010, 1, 1),
            school_class=school_class,
            province='Unknown',
            district='Unknown',
            sector='Unknown',
            cell='Unknown',
            village='Unknown',
            admission_date=date(2026, 1, 1),
        )

    seen_attendance = set()
    for record in list(Attendance.objects.all()):
        school_class = get_class(record.class_name)
        student = get_student(record.student_name, school_class)
        key = (student.pk, record.date)
        if key in seen_attendance:
            record.delete()
            continue
        seen_attendance.add(key)
        record.school_class = school_class
        record.student = student
        record.term = term
        record.save(update_fields=['school_class', 'student', 'term'])

    for record in Exam.objects.all():
        record.subject_ref = get_subject(record.subject)
        record.term = term
        record.save(update_fields=['subject_ref', 'term'])

    for record in Mark.objects.all():
        school_class = get_class('Unassigned')
        student = get_student(record.student_name, school_class)
        record.student_ref = student
        record.subject_ref = get_subject(record.subject)
        record.school_class = student.school_class or school_class
        record.term = term
        record.save(update_fields=['student_ref', 'subject_ref', 'school_class', 'term'])

    for record in Note.objects.all():
        record.subject_ref = get_subject(record.subject)
        record.save(update_fields=['subject_ref'])

    for record in Payment.objects.all():
        school_class = get_class('Unassigned')
        student = get_student(record.student_name, school_class)
        record.student_ref = student
        record.term = term
        record.save(update_fields=['student_ref', 'term'])


class Migration(migrations.Migration):

    dependencies = [
        ('academics', '0001_initial'),
        ('school', '0001_initial'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name='AcademicYear',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('name', models.CharField(help_text='Example: 2026 or 2026-2027', max_length=20, unique=True)),
                ('start_date', models.DateField(blank=True, null=True)),
                ('end_date', models.DateField(blank=True, null=True)),
                ('is_active', models.BooleanField(default=False)),
                ('created_by', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='%(class)s_created', to=settings.AUTH_USER_MODEL)),
            ],
            options={'ordering': ['-is_active', '-start_date', 'name']},
        ),
        migrations.CreateModel(
            name='Term',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('name', models.CharField(help_text='Example: Term 1', max_length=50)),
                ('start_date', models.DateField(blank=True, null=True)),
                ('end_date', models.DateField(blank=True, null=True)),
                ('order', models.PositiveSmallIntegerField(default=1)),
                ('is_active', models.BooleanField(default=False)),
                ('academic_year', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='terms', to='academics.academicyear')),
                ('created_by', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='%(class)s_created', to=settings.AUTH_USER_MODEL)),
            ],
            options={
                'ordering': ['academic_year', 'order', 'name'],
                'constraints': [models.UniqueConstraint(fields=['academic_year', 'name'], name='unique_term_per_academic_year')],
            },
        ),
        migrations.CreateModel(
            name='Subject',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('name', models.CharField(max_length=120, unique=True)),
                ('code', models.CharField(blank=True, max_length=30, null=True, unique=True)),
                ('description', models.TextField(blank=True)),
                ('is_active', models.BooleanField(default=True)),
                ('created_by', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='%(class)s_created', to=settings.AUTH_USER_MODEL)),
            ],
            options={'ordering': ['name']},
        ),
        migrations.CreateModel(
            name='ClassSubject',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('school_class', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='class_subjects', to='school.schoolclass')),
                ('subject', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='class_subjects', to='academics.subject')),
                ('teacher', models.ForeignKey(blank=True, limit_choices_to={'role': 'TEACHER'}, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='class_subject_assignments', to=settings.AUTH_USER_MODEL)),
                ('term', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='class_subjects', to='academics.term')),
                ('created_by', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='%(class)s_created', to=settings.AUTH_USER_MODEL)),
            ],
            options={
                'ordering': ['school_class', 'subject', 'term'],
                'constraints': [models.UniqueConstraint(fields=['school_class', 'subject', 'term'], name='unique_subject_per_class_term')],
            },
        ),
        migrations.AddField(
            model_name='note',
            name='subject_ref',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='notes', to='academics.subject'),
        ),
        migrations.AddField(
            model_name='exam',
            name='subject_ref',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='exams', to='academics.subject'),
        ),
        migrations.AddField(
            model_name='exam',
            name='school_class',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='exams', to='school.schoolclass'),
        ),
        migrations.AddField(
            model_name='exam',
            name='term',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='exams', to='academics.term'),
        ),
        migrations.AddField(
            model_name='attendance',
            name='school_class',
            field=models.ForeignKey(null=True, on_delete=django.db.models.deletion.PROTECT, related_name='attendance_records', to='school.schoolclass'),
        ),
        migrations.AddField(
            model_name='attendance',
            name='student',
            field=models.ForeignKey(null=True, on_delete=django.db.models.deletion.PROTECT, related_name='attendance_records', to='school.student'),
        ),
        migrations.AddField(
            model_name='attendance',
            name='term',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='attendance_records', to='academics.term'),
        ),
        migrations.AddField(
            model_name='mark',
            name='student_ref',
            field=models.ForeignKey(null=True, on_delete=django.db.models.deletion.PROTECT, related_name='marks', to='school.student'),
        ),
        migrations.AddField(
            model_name='mark',
            name='subject_ref',
            field=models.ForeignKey(null=True, on_delete=django.db.models.deletion.PROTECT, related_name='marks', to='academics.subject'),
        ),
        migrations.AddField(
            model_name='mark',
            name='school_class',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='marks', to='school.schoolclass'),
        ),
        migrations.AddField(
            model_name='mark',
            name='term',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='marks', to='academics.term'),
        ),
        migrations.AddField(
            model_name='payment',
            name='student_ref',
            field=models.ForeignKey(null=True, on_delete=django.db.models.deletion.PROTECT, related_name='payments', to='school.student'),
        ),
        migrations.AddField(
            model_name='payment',
            name='term',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='payments', to='academics.term'),
        ),
        migrations.AddField(
            model_name='report',
            name='student',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='reports', to='school.student'),
        ),
        migrations.AddField(
            model_name='report',
            name='school_class',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='reports', to='school.schoolclass'),
        ),
        migrations.AddField(
            model_name='report',
            name='term',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='reports', to='academics.term'),
        ),
        migrations.RunPython(migrate_legacy_academic_data, migrations.RunPython.noop),
        migrations.RemoveField(model_name='note', name='subject'),
        migrations.RemoveField(model_name='exam', name='subject'),
        migrations.RemoveField(model_name='attendance', name='student_name'),
        migrations.RemoveField(model_name='attendance', name='class_name'),
        migrations.RemoveField(model_name='mark', name='student_name'),
        migrations.RemoveField(model_name='mark', name='subject'),
        migrations.RemoveField(model_name='payment', name='student_name'),
        migrations.RenameField(model_name='note', old_name='subject_ref', new_name='subject'),
        migrations.RenameField(model_name='exam', old_name='subject_ref', new_name='subject'),
        migrations.RenameField(model_name='mark', old_name='student_ref', new_name='student'),
        migrations.RenameField(model_name='mark', old_name='subject_ref', new_name='subject'),
        migrations.RenameField(model_name='payment', old_name='student_ref', new_name='student'),
        migrations.AlterField(
            model_name='attendance',
            name='school_class',
            field=models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='attendance_records', to='school.schoolclass'),
        ),
        migrations.AlterField(
            model_name='attendance',
            name='student',
            field=models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='attendance_records', to='school.student'),
        ),
        migrations.AlterField(
            model_name='attendance',
            name='date',
            field=models.DateField(default=date.today),
        ),
        migrations.AlterField(
            model_name='mark',
            name='student',
            field=models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='marks', to='school.student'),
        ),
        migrations.AlterField(
            model_name='mark',
            name='subject',
            field=models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='marks', to='academics.subject'),
        ),
        migrations.AlterField(
            model_name='payment',
            name='student',
            field=models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='payments', to='school.student'),
        ),
        migrations.AlterModelOptions(
            name='attendance',
            options={'ordering': ['-date', 'student__last_name', 'student__first_name']},
        ),
        migrations.AddConstraint(
            model_name='attendance',
            constraint=models.UniqueConstraint(fields=['student', 'date'], name='unique_student_attendance_date'),
        ),
    ]
