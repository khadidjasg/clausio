import pytest
from rest_framework.test import APIClient


@pytest.fixture(autouse=True)
def _reset_throttle_cache():
    """Resets the shared cache between tests to prevent spurious 429s
    from rate limiting bleeding across test cases."""
    from django.core.cache import cache

    cache.clear()
    yield
    cache.clear()


@pytest.fixture
def api_client():
    return APIClient()


@pytest.fixture
def user(db):
    from django.contrib.auth import get_user_model

    return get_user_model().objects.create_user(
        username="test_freelancer",
        email="test@clausio.dev",
        password="Test1234pass",
        email_verified=True,
    )


@pytest.fixture
def authenticated_client(api_client, user):
    api_client.force_authenticate(user=user)
    return api_client
