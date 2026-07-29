"""
Backend d'envoi d'email reel via l'API HTTP de Resend.

Pourquoi une API HTTP plutot que du SMTP classique : Render (et beaucoup de
plateformes gratuites) bloquent le trafic SMTP sortant (port 25/587), mais
jamais le HTTPS normal. Resend expose une API REST simple sur HTTPS, donc ce
backend fonctionnera aussi bien en local qu'une fois deploye, sans changement.

Activation : mettre EMAIL_BACKEND=core.infrastructure.resend_email_backend.ResendEmailBackend
et RESEND_API_KEY=re_... dans le .env. Sans cle configuree, aucun envoi n'a
lieu (fail_silently gere l'absence de cle proprement, comme un flag de secours).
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
                    "RESEND_API_KEY manquant : impossible d'envoyer un email reel. "
                    "Ajoute-le dans .env ou repasse EMAIL_BACKEND en console pour le dev."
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
                        f"Resend a refuse l'envoi ({response.status_code}) : {response.text}"
                    )
            except requests.RequestException:
                if not self.fail_silently:
                    raise

        return sent_count
