import logging
import os

from flask import current_app, render_template
from flask_mail import Message
from rq import Queue, Retry

from ..extensions import mail, rq_redis

logger = logging.getLogger(__name__)


def send_email_job(to, subject, template, **data):
    """Render and send one email. Runs in an RQ worker process."""
    logger.info("Izvršavam imejl posao u procesu PID %s", os.getpid())
    # RQ executes jobs in a separate process; establish its own Flask context.
    from .. import create_app

    app = create_app()
    with app.app_context():
        html = render_template(f"emails/{template}.html", **data)
        message = Message(
            subject=subject,
            recipients=[to],
            html=html,
            sender=current_app.config.get("MAIL_DEFAULT_SENDER"),
        )
        mail.send(message)


def enqueue_email(to, subject, template, **data):
    """Queue an email without making SMTP availability part of the HTTP request."""
    try:
        queue = Queue("emails", connection=rq_redis)
        return queue.enqueue(
            send_email_job,
            to,
            subject,
            template,
            **data,
            retry=Retry(max=3, interval=[10, 60, 300]),
        )
    except Exception:
        logger.exception("Nije moguće staviti imejl u RQ red")
        return None
