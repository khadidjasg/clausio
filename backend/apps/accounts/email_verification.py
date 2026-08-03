"""
Verification d'email par code a 6 chiffres (au lieu d'un lien clique).

Choix assume : un code tape par l'utilisateur est plus robuste qu'un lien
cliquable en production -- pas d'URL frontend a coder en dur cote backend,
pas de risque que des scanners d'email (antivirus, Outlook Safe Links)
invalident le lien avant que l'utilisateur ne clique dessus.

Le login est BLOQUE (403, code "email_not_verified") tant que l'email n'est
pas confirme pour les comptes crees via email/mot de passe. Les comptes
Google/GitHub sont exemptes : ces fournisseurs verifient deja l'email eux-
memes avant de nous le transmettre.
"""

import secrets
from datetime import timedelta

from django.core.mail import send_mail
from django.utils import timezone

CODE_VALIDITY = timedelta(minutes=5)


def _generate_code() -> str:
    # secrets (pas random) : generateur cryptographiquement sur, essentiel
    # puisque ce code protege un acces (meme si la fenetre est courte).
    return f"{secrets.randbelow(1_000_000):06d}"


def send_verification_email(user):
    code = _generate_code()
    user.email_verification_code = code
    user.email_verification_code_expires_at = timezone.now() + CODE_VALIDITY
    user.save(update_fields=["email_verification_code", "email_verification_code_expires_at"])

    # En dev, EMAIL_BACKEND = console : le code s'affiche dans les logs
    # docker compose logs backend, pas de vrai envoi tant que le SMTP n'est
    # pas configure en prod (voir EMAIL_BACKEND dans settings/base.py).
    send_mail(
        subject="Ton code de verification - Clausio",
        message=(
            f"Bienvenue sur Clausio !\n\n"
            f"Ton code de verification : {code}\n"
            f"Valable 5 minutes."
        ),
        from_email=None,
        recipient_list=[user.email],
        fail_silently=True,
    )
    return code


def verify_code(email: str, code: str):
    from django.contrib.auth import get_user_model

    User = get_user_model()
    try:
        user = User.objects.get(email__iexact=email)
    except User.DoesNotExist:
        return None

    if not user.email_verification_code or not code:
        return None
    if user.email_verification_code != code:
        return None
    if user.email_verification_code_expires_at is None:
        return None
    if timezone.now() > user.email_verification_code_expires_at:
        return None

    user.email_verified = True
    user.email_verification_code = None
    user.email_verification_code_expires_at = None
    user.save(
        update_fields=[
            "email_verified",
            "email_verification_code",
            "email_verification_code_expires_at",
        ]
    )
    return user


def send_password_reset_email(user):
    code = _generate_code()
    user.password_reset_code = code
    user.password_reset_code_expires_at = timezone.now() + CODE_VALIDITY
    user.save(update_fields=["password_reset_code", "password_reset_code_expires_at"])

    send_mail(
        subject="Reinitialisation de mot de passe - Clausio",
        message=(
            f"Tu as demande a reinitialiser ton mot de passe.\n\n"
            f"Ton code : {code}\n"
            f"Valable 5 minutes. Si tu n'es pas a l'origine de cette demande, ignore cet email."
        ),
        from_email=None,
        recipient_list=[user.email],
        fail_silently=True,
    )
    return code


def verify_password_reset_code(email: str, code: str):
    """Retourne l'utilisateur si le code est valide, SANS consommer le code
    (la consommation se fait explicitement apres avoir change le mot de passe,
    voir reset_password ci-dessous) ni marquer quoi que ce soit d'autre."""
    from django.contrib.auth import get_user_model

    User = get_user_model()
    try:
        user = User.objects.get(email__iexact=email)
    except User.DoesNotExist:
        return None

    if not user.password_reset_code or not code:
        return None
    if user.password_reset_code != code:
        return None
    if user.password_reset_code_expires_at is None:
        return None
    if timezone.now() > user.password_reset_code_expires_at:
        return None

    return user


def reset_password(email: str, code: str, new_password: str):
    user = verify_password_reset_code(email, code)
    if user is None:
        return None

    user.set_password(new_password)
    user.password_reset_code = None
    user.password_reset_code_expires_at = None
    user.save(update_fields=["password", "password_reset_code", "password_reset_code_expires_at"])
    return user
