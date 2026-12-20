from unittest.mock import Mock

from app.services import email_service


def test_enqueue_email_adds_job_to_emails_queue_with_retries(monkeypatch):
    queue = Mock()
    job = object()
    retry = object()
    queue.enqueue.return_value = job
    queue_factory = Mock(return_value=queue)
    retry_factory = Mock(return_value=retry)
    monkeypatch.setattr(email_service, "Queue", queue_factory)
    monkeypatch.setattr(email_service, "Retry", retry_factory)

    result = email_service.enqueue_email(
        "ana@example.com",
        "Probni imejl",
        "proba",
        ime="Ana",
        description="Podatak za šablon",
        meta="Još jedan podatak za šablon",
    )

    assert result is job
    queue_factory.assert_called_once_with("emails", connection=email_service.rq_redis)
    retry_factory.assert_called_once_with(max=3, interval=[10, 60, 300])
    queue.enqueue.assert_called_once_with(
        email_service.send_email_job,
        args=("ana@example.com", "Probni imejl", "proba"),
        kwargs={
            "ime": "Ana",
            "description": "Podatak za šablon",
            "meta": "Još jedan podatak za šablon",
        },
        retry=retry,
    )


def test_enqueue_email_logs_and_swallows_redis_error(monkeypatch, caplog):
    queue_factory = Mock(side_effect=ConnectionError("Redis nije dostupan"))
    monkeypatch.setattr(email_service, "Queue", queue_factory)

    result = email_service.enqueue_email(
        "ana@example.com", "Probni imejl", "proba", ime="Ana"
    )

    assert result is None
    assert "Nije moguće staviti imejl u RQ red" in caplog.text


def test_send_email_job_sends_html_with_escaped_user_content(
    web_app, monkeypatch
):
    web_app.config["MAIL_DEFAULT_SENDER"] = "noreply@example.test"
    create_app_mock = Mock(return_value=web_app)
    mail_send_mock = Mock()
    monkeypatch.setattr("app.create_app", create_app_mock)
    monkeypatch.setattr(email_service.mail, "send", mail_send_mock)

    email_service.send_email_job(
        "ana@example.com",
        "Probni imejl",
        "proba",
        ime="Ana",
        poruka="<script>alert('x')</script>",
    )

    create_app_mock.assert_called_once_with()
    mail_send_mock.assert_called_once()
    message = mail_send_mock.call_args.args[0]
    assert message.recipients == ["ana@example.com"]
    assert message.subject == "Probni imejl"
    assert message.sender == "noreply@example.test"
    assert "&lt;script&gt;alert(&#39;x&#39;)&lt;/script&gt;" in message.html
