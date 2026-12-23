"""Site-wide contact details and active announcements."""

from django.db.models import Q
from django.utils import timezone

from .models import Announcement, SchoolProfile


def school_context(request):
    """Expose school details and current notices to every template."""

    today = timezone.localdate()
    announcements = Announcement.objects.filter(is_active=True).filter(
        Q(start_date__isnull=True) | Q(start_date__lte=today)
    ).filter(
        Q(end_date__isnull=True) | Q(end_date__gte=today)
    )[:5]

    return {
        'school_profile': SchoolProfile.objects.order_by('pk').first(),
        'school_announcements': announcements,
    }
