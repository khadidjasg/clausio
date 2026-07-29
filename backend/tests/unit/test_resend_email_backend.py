from unittest.mock import Mock, patch

from django.core.mail import EmailMessage
from django.test import override_settings

from core.infrastructure.resend_email_backend import ResendEmailBackend


class TestResendEmailBackend:
    @override_settings(RESEND_API_KEY="re_fake_key")
    @patch("core.infrastructure.resend_email_backend.requests.post")
    def test_sends_email_via_resend_api(self, mock_post):
        mock_post.return_value = Mock(status_code=200)
        backend = ResendEmailBackend()
        message = EmailMessage(
            subject="Test", body="Contenu", from_email="onboarding@resend.dev", to=["x@y.com"]
        )

        sent = backend.send_messages([message])

        assert sent == 1
        mock_post.assert_called_once()
        call_kwargs = mock_post.call_args.kwargs
        assert call_kwargs["headers"]["Authorization"] == "Bearer re_fake_key"
        assert call_kwargs["json"]["to"] == ["x@y.com"]

    @override_settings(RESEND_API_KEY="")
    def test_does_nothing_silently_without_api_key(self):
        backend = ResendEmailBackend(fail_silently=True)
        message = EmailMessage(
            subject="Test", body="Contenu", from_email="onboarding@resend.dev", to=["x@y.com"]
        )

        sent = backend.send_messages([message])
        assert sent == 0

    @override_settings(RESEND_API_KEY="re_fake_key")
    @patch("core.infrastructure.resend_email_backend.requests.post")
    def test_raises_when_resend_rejects_and_not_fail_silently(self, mock_post):
        mock_post.return_value = Mock(status_code=422, text="domain not verified")
        backend = ResendEmailBackend(fail_silently=False)
        message = EmailMessage(
            subject="Test", body="Contenu", from_email="onboarding@resend.dev", to=["x@y.com"]
        )

        import pytest

        with pytest.raises(RuntimeError):
            backend.send_messages([message])
