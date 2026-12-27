from smtplib import SMTPException

from celery import shared_task
from django.conf import settings
from django.core.mail import send_mail
from django.template.loader import render_to_string


@shared_task(autoretry_for=(SMTPException, OSError), retry_backoff=30, retry_backoff_max=1800, max_retries=5)
def send_email(to, subject, paragraphs, link="", link_label="Open SkillSwap"):
    context = {
        "subject": subject,
        "paragraphs": paragraphs,
        "url": f"{settings.FRONTEND_URL}{link}" if link else "",
        "link_label": link_label,
    }
    send_mail(
        subject=" ".join(subject.split()),
        message=render_to_string("email/message.txt", context),
        html_message=render_to_string("email/message.html", context),
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[to],
    )
