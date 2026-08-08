"""
Email verification via a 6-digit code (instead of a clickable link).

Deliberate choice: a code typed in by the user is more robust than a
clickable link in production -- no frontend URL to hardcode server-side,
no risk of email scanners (antivirus, Outlook Safe Links) invalidating
the link before the user clicks it.

Login is BLOCKED (403, code "email_not_verified") until the email is
confirmed for accounts created via email/password. Google/GitHub accounts
are exempt: those providers already verify the email themselves before
passing it to us.
"""

import secrets
from datetime import timedelta

from django.core.mail import send_mail
from django.utils import timezone

CODE_VALIDITY = timedelta(minutes=5)


def _generate_code() -> str:
    # secrets (not random): cryptographically secure generator, essential
    # since this code protects access (even with a short validity window).
    return f"{secrets.randbelow(1_000_000):06d}"


def send_verification_email(user):
    code = _generate_code()
    user.email_verification_code = code
    user.email_verification_code_expires_at = timezone.now() + CODE_VALIDITY
    user.save(update_fields=["email_verification_code", "email_verification_code_expires_at"])

    # In dev, EMAIL_BACKEND = console: the code appears in the
    # docker compose logs backend logs, no real send until SMTP is
    # configured in production (see EMAIL_BACKEND in settings/base.py).
    send_mail(
        subject="Your verification code - Clausio",
        message=(
            f"Welcome to Clausio!\n\n"
            f"Your verification code: {code}\n"
            f"Valid for 5 minutes."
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


def send_email_change_verification(user, new_email: str) -> str:
    """Starts an email change: stores the requested address as `pending_email`
    and sends the code THERE (not to the current address) -- this doubles as
    proof the user actually owns the new inbox. `user.email` is untouched
    until `confirm_email_change` succeeds."""
    code = _generate_code()
    user.pending_email = new_email
    user.pending_email_code = code
    user.pending_email_code_expires_at = timezone.now() + CODE_VALIDITY
    user.save(
        update_fields=["pending_email", "pending_email_code", "pending_email_code_expires_at"]
    )

    send_mail(
        subject="Confirm your new email - Clausio",
        message=(
            f"You asked to change your Clausio account email to {new_email}.\n\n"
            f"Your verification code: {code}\n"
            f"Valid for 5 minutes. If you didn't request this, you can ignore this email."
        ),
        from_email=None,
        recipient_list=[new_email],
        fail_silently=True,
    )
    return code


def confirm_email_change(user, code: str) -> bool:
    """Applies the pending email change if `code` matches and hasn't expired.
    Returns False (without raising) on any mismatch/expiry/absence -- callers
    turn that into a 400 response."""
    if not user.pending_email or not user.pending_email_code or not code:
        return False
    if user.pending_email_code != code:
        return False
    if user.pending_email_code_expires_at is None:
        return False
    if timezone.now() > user.pending_email_code_expires_at:
        return False

    user.email = user.pending_email
    # `username` is an internal, auto-generated technical field (see
    # _generate_unique_username) that login never uses -- login always looks
    # up by `email__iexact`. Deliberately left untouched here.
    user.pending_email = None
    user.pending_email_code = None
    user.pending_email_code_expires_at = None
    user.save(
        update_fields=[
            "email",
            "pending_email",
            "pending_email_code",
            "pending_email_code_expires_at",
        ]
    )
    return True


def send_password_reset_email(user):
    code = _generate_code()
    user.password_reset_code = code
    user.password_reset_code_expires_at = timezone.now() + CODE_VALIDITY
    user.save(update_fields=["password_reset_code", "password_reset_code_expires_at"])

    send_mail(
        subject="Password reset - Clausio",
        message=(
            f"You requested to reset your password.\n\n"
            f"Your code: {code}\n"
            f"Valid for 5 minutes. If you did not request this, ignore this email."
        ),
        from_email=None,
        recipient_list=[user.email],
        fail_silently=True,
    )
    return code


def verify_password_reset_code(email: str, code: str):
    """Returns the user if the code is valid, WITHOUT consuming the code
    (consumption happens explicitly after the password has been changed,
    see reset_password below) or marking anything else."""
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
