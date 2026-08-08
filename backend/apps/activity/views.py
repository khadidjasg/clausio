from drf_spectacular.utils import OpenApiParameter, extend_schema, extend_schema_view
from rest_framework import filters, viewsets

from .models import Activity
from .serializers import ActivitySerializer


@extend_schema_view(
    list=extend_schema(
        summary="List activity feed entries",
        description=(
            "Returns the authenticated user's activity feed (dashboard "
            "timeline), most recent first."
        ),
        parameters=[
            OpenApiParameter(
                "source",
                str,
                OpenApiParameter.QUERY,
                description="Exact match on entry source, e.g. `Manual` or `Upload`.",
            ),
            OpenApiParameter(
                "search",
                str,
                OpenApiParameter.QUERY,
                description="Free-text search across title and description.",
            ),
        ],
    ),
    retrieve=extend_schema(summary="Retrieve an activity feed entry"),
)
@extend_schema(tags=["Activity"])
class ActivityViewSet(viewsets.ReadOnlyModelViewSet):
    """Read-only activity feed for the authenticated user.

    Supports filtering by ?source= and searching by ?search=.
    Entries are created server-side via services.log_activity only.
    """

    serializer_class = ActivitySerializer
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ["title", "description"]
    ordering_fields = ["created_at"]
    ordering = ["-created_at"]

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return Activity.objects.none()
        queryset = Activity.objects.filter(owner=self.request.user)

        source_param = self.request.query_params.get("source")
        if source_param:
            queryset = queryset.filter(source=source_param)

        return queryset
