from celery import shared_task
from django.conf import settings
from django.core.mail import send_mail
from materials.models import Course, Subscription


@shared_task
def send_course_update_email(course_id: int):
    """Отправляет уведомление на почту всем подписчикам курса."""
    course = Course.objects.filter(pk=course_id).first()
    if not course:
        return

    subscriptions = Subscription.objects.filter(course=course).select_related('user')
    recipient_list = [sub.user.email for sub in subscriptions if sub.user.email]

    if recipient_list:
        send_mail(
            subject=f'Обновление материалов курса «{course.title}»',
            message=f'Здравствуйте! Материалы курса «{course.title}» были обновлены. Зайдите на платформу, чтобы ознакомиться с изменениями.',
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=recipient_list,
            fail_silently=False,
        )
