from django.db import migrations


DEFAULT_CLASSES = [
    ('NURSERY', 'Nursery'),
    ('PRIMARY 1', 'Primary 1'),
    ('PRIMARY 2', 'Primary 2'),
    ('PRIMARY 3', 'Primary 3'),
    ('PRIMARY 4', 'Primary 4'),
    ('PRIMARY 5', 'Primary 5'),
    ('PRIMARY 6', 'Primary 6'),
    ('SECONDARY 1', 'Secondary 1'),
    ('SECONDARY 2', 'Secondary 2'),
    ('SECONDARY 3', 'Secondary 3'),
    ('SECONDARY 4', 'Secondary 4'),
    ('SECONDARY 5', 'Secondary 5'),
    ('SECONDARY 6', 'Secondary 6'),
]


def seed_default_classes(apps, schema_editor):
    SchoolClass = apps.get_model('school', 'SchoolClass')
    for name, grade_level in DEFAULT_CLASSES:
        SchoolClass.objects.get_or_create(
            name=name,
            defaults={
                'grade_level': grade_level,
                'academic_year': '2026',
                'capacity': 40,
            },
        )


class Migration(migrations.Migration):

    dependencies = [
        ('school', '0001_initial'),
    ]

    operations = [
        migrations.RunPython(seed_default_classes, migrations.RunPython.noop),
    ]
