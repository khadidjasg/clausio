from rest_framework.throttling import AnonRateThrottle


class AuthRateThrottle(AnonRateThrottle):
    """Limits the number of register/login/oauth attempts per IP.
    Prevents password brute-forcing and account spam."""

    scope = "auth"
