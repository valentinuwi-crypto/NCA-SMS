"""Seed editable school contact details and starter announcements."""

from django.db import migrations
from django.utils import timezone


SEEDED_ANNOUNCEMENTS = [
    (
        'Welcome to the 2026-2027 academic year',
        'Term 1 runs from 1 September to 18 December 2026. Please make sure '
        'learners are registered and class subjects are assigned.',
        1,
    ),
    (
        'Report card review',
        'Sample report cards are available to preview. Edit or remove these '
        'announcements in Django Admin when the school notices are confirmed.',
        2,
    ),
]


def seed_site_content(apps, schema_editor):
    SchoolProfile = apps.get_model('school', 'SchoolProfile')
    Announcement = apps.get_model('school', 'Announcement')

    SchoolProfile.objects.get_or_create(
        pk=1,
        defaults={
            'school_name': 'NCA School',
            'tagline': 'NCA-School-Management-System',
        },
    )

    today = timezone.localdate()
    for title, message, order in SEEDED_ANNOUNCEMENTS:
        Announcement.objects.get_or_create(
            title=title,
            defaults={
                'message': message,
                'is_active': True,
                'start_date': today,
                'order': order,
            },
        )


def remove_site_content(apps, schema_editor):
    SchoolProfile = apps.get_model('school', 'SchoolProfile')
    Announcement = apps.get_model('school', 'Announcement')
    Announcement.objects.filter(title__in=[item[0] for item in SEEDED_ANNOUNCEMENTS]).delete()
    SchoolProfile.objects.filter(pk=1).delete()


class Migration(migrations.Migration):

    dependencies = [
        ('school', '0004_announcement_schoolprofile'),
    ]

    operations = [
        migrations.RunPython(seed_site_content, remove_site_content),
    ]
