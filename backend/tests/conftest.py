import pytest
from rest_framework.test import APIClient


@pytest.fixture(autouse=True)
def _reset_throttle_cache():
    """Le rate-limiting anti brute-force (voir AuthRateThrottle) partage un
    cache entre tests s'il n'est pas reinitialise, ce qui provoquerait des
    429 parasites sans rapport avec ce que chaque test verifie reellement."""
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
        username="freelance_test",
        email="test@clausio.dev",
        password="motdepasse123",
        email_verified=True,
    )


@pytest.fixture
def authenticated_client(api_client, user):
    api_client.force_authenticate(user=user)
    return api_client
