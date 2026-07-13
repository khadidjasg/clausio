from rest_framework.routers import DefaultRouter

from .views import SpecificationViewSet

router = DefaultRouter()
router.register("", SpecificationViewSet, basename="specification")

urlpatterns = router.urls
