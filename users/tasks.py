from datetime import timedelta
from celery import shared_task
from django.utils import timezone
from users.models import User


@shared_task
def block_inactive_users():
    """Блокирует пользователей, которые не заходили на платформу более 30 дней."""
    month_ago = timezone.now() - timedelta(days=30)
    inactive_users = User.objects.filter(
        last_login__lt=month_ago,
        is_active=True,
        is_superuser=False,
    )
    updated_count = inactive_users.update(is_active=False)
    return f'Заблокировано пользователей: {updated_count}'
