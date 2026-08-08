"""
Resend HTTP API email backend.

Why HTTP over SMTP: many platforms block outbound SMTP (ports 25/587)
but allow HTTPS. Resend's REST API works identically locally and deployed.

Activation: set EMAIL_BACKEND to this module and RESEND_API_KEY in .env.
With no key, fail_silently returns 0 (safe fallback for dev).
"""

import requests
from django.conf import settings
from django.core.mail.backends.base import BaseEmailBackend


class ResendEmailBackend(BaseEmailBackend):
    API_URL = "https://api.resend.com/emails"

    def send_messages(self, email_messages):
        if not email_messages:
            return 0

        api_key = getattr(settings, "RESEND_API_KEY", "")
        if not api_key:
            if not self.fail_silently:
                raise ValueError(
                    "RESEND_API_KEY is missing. Add it to .env or use "
                    "django.core.mail.backends.console.EmailBackend for dev."
                )
            return 0

        sent_count = 0
        for message in email_messages:
            payload = {
                "from": message.from_email,
                "to": list(message.to),
                "subject": message.subject,
                "text": message.body,
            }
            try:
                response = requests.post(
                    self.API_URL,
                    headers={
                        "Authorization": f"Bearer {api_key}",
                        "Content-Type": "application/json",
                    },
                    json=payload,
                    timeout=10,
                )
                if response.status_code in (200, 201):
                    sent_count += 1
                elif not self.fail_silently:
                    raise RuntimeError(
                        f"Resend refused to send ({response.status_code}): {response.text}"
                    )
            except requests.RequestException:
                if not self.fail_silently:
                    raise

        return sent_count
