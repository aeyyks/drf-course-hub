from datetime import timedelta

from celery import shared_task
from django.utils import timezone

from users.models import User


@shared_task
def deactivate_inactive_users():
    cutoff = timezone.now() - timedelta(days=30)
    return User.objects.filter(
        is_active=True,
        is_superuser=False,
        last_login__lt=cutoff,
    ).update(is_active=False)
