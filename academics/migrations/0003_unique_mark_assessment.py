from django.db import migrations, models


def dedupe_marks(apps, schema_editor):
    """Keep one mark per learner/subject/term/assessment before adding the constraint."""
    Mark = apps.get_model('academics', 'Mark')
    seen = set()
    for mark in Mark.objects.order_by('pk').iterator():
        key = (mark.student_id, mark.subject_id, mark.term_id, mark.assessment_name)
        if key in seen:
            mark.delete()
        else:
            seen.add(key)


class Migration(migrations.Migration):

    dependencies = [
        ('academics', '0002_academic_structure'),
    ]

    operations = [
        migrations.RunPython(dedupe_marks, migrations.RunPython.noop),
        migrations.AddConstraint(
            model_name='mark',
            constraint=models.UniqueConstraint(
                fields=['student', 'subject', 'term', 'assessment_name'],
                name='unique_mark_per_student_subject_term_assessment',
            ),
        ),
    ]
