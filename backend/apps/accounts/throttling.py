from rest_framework.throttling import AnonRateThrottle


class AuthRateThrottle(AnonRateThrottle):
    """Limite le nombre de tentatives register/login/oauth par IP.
    Empeche le brute-force sur les mots de passe et le spam de comptes."""

    scope = "auth"
