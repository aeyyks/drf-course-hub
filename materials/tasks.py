from celery import shared_task
from django.core.mail import send_mail

from materials.models import Course, Subscription


@shared_task
def send_course_update_email(course_id):
    course = Course.objects.filter(pk=course_id).first()
    if not course:
        return

    emails = list(
        Subscription.objects.filter(course=course)
        .select_related('user')
        .values_list('user__email', flat=True)
    )
    if not emails:
        return

    send_mail(
        subject=f'Обновление курса «{course.title}»',
        message=f'Материалы курса «{course.title}» были обновлены.',
        from_email='noreply@example.com',
        recipient_list=emails,
        fail_silently=False,
    )
