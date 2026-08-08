from django.utils import timezone
from drf_spectacular.utils import (
    OpenApiParameter,
    OpenApiResponse,
    extend_schema,
    extend_schema_view,
    inline_serializer,
)
from rest_framework import filters, serializers, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied
from rest_framework.response import Response

from apps.activity.services import log_activity
from apps.billing.models import Subscription
from apps.billing.plans import get_plan

from .models import Client, Project
from .serializers import ClientSerializer, ProjectSerializer

# Shared response shape for the two bulk "delete all" actions below.
DeleteAllResponseSerializer = inline_serializer(
    "DeleteAllResponse",
    {"deleted": serializers.IntegerField(help_text="Number of rows removed.")},
)


@extend_schema_view(
    list=extend_schema(
        summary="List clients",
        description="Returns the authenticated user's clients. Supports search and ordering.",
        parameters=[
            OpenApiParameter(
                "search",
                str,
                OpenApiParameter.QUERY,
                description="Free-text search across name, email, company and phone number.",
            ),
            OpenApiParameter(
                "ordering",
                str,
                OpenApiParameter.QUERY,
                description="Sort field, e.g. `name` or `-created_at` (prefix `-` for descending).",
            ),
        ],
    ),
    retrieve=extend_schema(summary="Retrieve a client"),
    create=extend_schema(summary="Create a client"),
    update=extend_schema(summary="Replace a client"),
    partial_update=extend_schema(summary="Partially update a client"),
    destroy=extend_schema(summary="Delete a client"),
)
@extend_schema(tags=["Clients"])
class ClientViewSet(viewsets.ModelViewSet):
    """CRUD on the authenticated user's clients. Each client belongs to exactly one owner."""

    serializer_class = ClientSerializer
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    # ?search=acme -> searches name, email, company and phone number
    search_fields = ["name", "email", "company", "phone_number"]
    # ?ordering=name or ?ordering=-created_at (the - reverses the sort)
    ordering_fields = ["name", "created_at", "updated_at"]

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return Client.objects.none()
        return Client.objects.filter(owner=self.request.user)

    def perform_create(self, serializer):
        client = serializer.save(owner=self.request.user)
        log_activity(
            owner=self.request.user,
            title="Client added",
            description=f"{client.name} · {client.company}" if client.company else client.name,
            source="Manual",
            client=client,
        )

    @extend_schema(
        summary="Delete all clients",
        description=(
            "Permanently deletes every client owned by the authenticated user. "
            "Each client's projects are removed too (Project.client is "
            "on_delete=CASCADE), so this also wipes the user's project list. "
            "This action cannot be undone."
        ),
        responses={200: DeleteAllResponseSerializer},
    )
    @action(detail=False, methods=["delete"], url_path="delete-all")
    def delete_all(self, request):
        # Registered as a "list" action (detail=False), so the router exposes
        # it at /clients/delete-all/ -- resolved *before* the /clients/{pk}/
        # detail route, so it can never be shadowed by a client whose id
        # happens to be "delete-all".
        queryset = self.get_queryset()
        # .delete() returns the TOTAL row count across every cascaded model
        # (clients + their projects), not just clients -- capture the client
        # count separately so the activity log stays accurate.
        client_count = queryset.count()
        queryset.delete()
        # No specific client/project to attach this entry to (they're all
        # gone), so it's logged as a standalone, unlinked activity entry.
        log_activity(
            owner=request.user,
            title="All clients deleted",
            description=f"{client_count} client(s) removed, including their projects.",
            source="Manual",
        )
        return Response({"deleted": client_count}, status=status.HTTP_200_OK)


@extend_schema_view(
    list=extend_schema(
        summary="List projects",
        description=(
            "Returns the authenticated user's projects. Supports search, "
            "ordering and exact filtering."
        ),
        parameters=[
            OpenApiParameter(
                "search",
                str,
                OpenApiParameter.QUERY,
                description="Free-text search across project name and description.",
            ),
            OpenApiParameter(
                "ordering",
                str,
                OpenApiParameter.QUERY,
                description=(
                    "Sort field, e.g. `deadline` or `-progress` "
                    "(prefix `-` for descending)."
                ),
            ),
            OpenApiParameter(
                "status", str, OpenApiParameter.QUERY, description="Exact match on project status."
            ),
            OpenApiParameter(
                "source", str, OpenApiParameter.QUERY, description="Exact match on project source."
            ),
            OpenApiParameter(
                "clientId", int, OpenApiParameter.QUERY, description="Restrict to a single client."
            ),
        ],
    ),
    retrieve=extend_schema(summary="Retrieve a project"),
    create=extend_schema(
        summary="Create a project",
        responses={
            201: ProjectSerializer,
            403: OpenApiResponse(description="Monthly project quota reached for the current plan."),
        },
    ),
    update=extend_schema(summary="Replace a project"),
    partial_update=extend_schema(summary="Partially update a project"),
    destroy=extend_schema(summary="Delete a project"),
)
@extend_schema(tags=["Clients"])
class ProjectViewSet(viewsets.ModelViewSet):
    """CRUD on the authenticated user's projects.

    `status` and `progress` are derived server-side and read-only. Project
    creation is capped by the user's subscription plan (see `apps.billing`).
    """

    serializer_class = ProjectSerializer
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    # ?search=redesign -> searches project name and description
    search_fields = ["name", "description"]
    ordering_fields = ["name", "created_at", "updated_at", "deadline", "progress"]

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return Project.objects.none()
        queryset = Project.objects.filter(owner=self.request.user)

        # Exact, combinable filters: ?status=Draft&source=Manual&clientId=3
        status_param = self.request.query_params.get("status")
        if status_param:
            queryset = queryset.filter(status=status_param)

        source_param = self.request.query_params.get("source")
        if source_param:
            queryset = queryset.filter(source=source_param)

        client_id = self.request.query_params.get("clientId")
        if client_id:
            queryset = queryset.filter(client_id=client_id)

        return queryset

    def perform_create(self, serializer):
        self._enforce_project_limit(self.request.user)
        project = serializer.save(owner=self.request.user)
        log_activity(
            owner=self.request.user,
            title="Project created",
            description=f"{project.name} · {project.client.name}",
            source="Manual",
            project=project,
            client=project.client,
        )

    @staticmethod
    def _enforce_project_limit(user) -> None:
        """Blocks project creation when the user's monthly project quota
        is reached. Unlimited plans skip the check."""
        subscription, _ = Subscription.objects.get_or_create(user=user)
        plan = get_plan(subscription.plan_id)
        if plan is None:
            return

        limit = plan["limits"]["projects"]
        if limit == "unlimited":
            return

        now = timezone.now()
        projects_this_month = Project.objects.filter(
            owner=user, created_at__year=now.year, created_at__month=now.month
        ).count()

        if projects_this_month >= limit:
            raise PermissionDenied(
                {
                    "detail": (
                        f"You've reached the {plan['name']} plan limit of "
                        f"{limit} project(s) per month. Upgrade your plan to "
                        "create more."
                    ),
                    "code": "project_limit_reached",
                    "limit": limit,
                    "planId": plan["id"],
                }
            )

    @extend_schema(
        summary="Delete all projects",
        description=(
            "Permanently deletes every project owned by the authenticated "
            "user. Clients themselves are NOT deleted. This action cannot "
            "be undone."
        ),
        responses={200: DeleteAllResponseSerializer},
    )
    @action(detail=False, methods=["delete"], url_path="delete-all")
    def delete_all(self, request):
        # Registered as a "list" action (detail=False), so the router
        # exposes it at /clients/projects/delete-all/, resolved before the
        # /clients/projects/{pk}/ detail route.
        deleted_count, _ = self.get_queryset().delete()
        log_activity(
            owner=request.user,
            title="All projects deleted",
            description=f"{deleted_count} project(s) removed.",
            source="Manual",
        )
        return Response({"deleted": deleted_count}, status=status.HTTP_200_OK)
