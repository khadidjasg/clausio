import uuid

from drf_spectacular.utils import OpenApiResponse, extend_schema, extend_schema_view
from rest_framework import parsers, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import ActiveDraft, DraftImage
from .serializers import (
    ActiveDraftSerializer,
    DocumentSectionSerializer,
    DraftImageSerializer,
    SectionsOnlySerializer,
)


def _get_draft(user) -> ActiveDraft | None:
    return ActiveDraft.objects.filter(owner=user).first()


@extend_schema_view(
    get=extend_schema(
        summary="Get the active draft",
        description=(
            "Returns the user's scratch document (the in-progress, not-yet-saved "
            "contract draft). Returns `null` if none exists yet — a brand-new "
            "account has no draft."
        ),
        responses={200: ActiveDraftSerializer},
    ),
    put=extend_schema(
        summary="Replace the active draft",
        description="Full save of the scratch document. Creates it if it doesn't exist yet.",
    ),
    patch=extend_schema(
        summary="Partially update the active draft",
        description=(
            "Partial save of the scratch document. Behaves like a full save "
            "if no draft exists yet."
        ),
    ),
    delete=extend_schema(
        summary="Delete the active draft",
        responses={204: OpenApiResponse(description="Draft deleted (or none existed).")},
    ),
)
@extend_schema(tags=["Editor"])
class ActiveDraftView(APIView):
    """GET/PUT/PATCH/DELETE the user's active scratch document."""

    permission_classes = [permissions.IsAuthenticated]
    serializer_class = ActiveDraftSerializer

    def get(self, request):
        draft = _get_draft(request.user)
        if draft is None:
            # No draft yet is a normal state (e.g. brand-new account).
            return Response(None, status=status.HTTP_200_OK)
        return Response(ActiveDraftSerializer(draft, context={"request": request}).data)

    def put(self, request):
        draft = _get_draft(request.user)
        serializer = ActiveDraftSerializer(draft, data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)

    def patch(self, request):
        draft = _get_draft(request.user)
        if draft is None:
            # Nothing to patch — treat as a full save.
            serializer = ActiveDraftSerializer(data=request.data, context={"request": request})
        else:
            serializer = ActiveDraftSerializer(
                draft, data=request.data, partial=True, context={"request": request}
            )
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)

    def delete(self, request):
        ActiveDraft.objects.filter(owner=request.user).delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


@extend_schema_view(
    put=extend_schema(
        summary="Replace all sections of the active draft",
        description=(
            "Overwrites the full `sections` list of the user's active draft. "
            "Creates the draft if it doesn't exist yet."
        ),
        request=SectionsOnlySerializer,
        responses={200: DocumentSectionSerializer(many=True)},
    ),
    post=extend_schema(
        summary="Append a section to the active draft",
        description=(
            "Adds one section at the end of the active draft's `sections` list. "
            "An `id` is auto-generated if not provided."
        ),
        request=DocumentSectionSerializer,
        responses={201: DocumentSectionSerializer},
    ),
)
@extend_schema(tags=["Editor"])
class ActiveDraftSectionsView(APIView):
    """PUT (replace all) / POST (append one) on /editor/active/sections/."""

    permission_classes = [permissions.IsAuthenticated]
    serializer_class = SectionsOnlySerializer

    def put(self, request):
        draft = _get_draft(request.user)
        if draft is None:
            draft = ActiveDraft.objects.create(owner=request.user)
        serializer = SectionsOnlySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        draft.sections = serializer.validated_data["sections"]
        draft.save(update_fields=["sections", "updated_at"])
        return Response(draft.sections)

    def post(self, request):
        draft = _get_draft(request.user)
        if draft is None:
            draft = ActiveDraft.objects.create(owner=request.user)

        payload = dict(request.data)
        payload.setdefault("id", f"section-{uuid.uuid4().hex[:12]}")
        from .serializers import DocumentSectionSerializer

        section_serializer = DocumentSectionSerializer(data=payload)
        section_serializer.is_valid(raise_exception=True)
        new_section = section_serializer.validated_data

        draft.sections = [*draft.sections, new_section]
        draft.save(update_fields=["sections", "updated_at"])
        return Response(new_section, status=status.HTTP_201_CREATED)


@extend_schema_view(
    delete=extend_schema(
        summary="Delete a section from the active draft",
        description=(
            "Removes the section matching `section_id` from the active draft. "
            "Idempotent: returns 204 even if no draft or no matching section exists."
        ),
        responses={204: OpenApiResponse(description="Section removed (or already absent).")},
    ),
)
@extend_schema(tags=["Editor"])
class ActiveDraftSectionDetailView(APIView):
    """DELETE /editor/active/sections/<section_id>/"""

    permission_classes = [permissions.IsAuthenticated]

    def delete(self, request, section_id: str):
        draft = _get_draft(request.user)
        if draft is None:
            return Response(status=status.HTTP_204_NO_CONTENT)
        draft.sections = [s for s in draft.sections if s.get("id") != section_id]
        draft.save(update_fields=["sections", "updated_at"])
        return Response(status=status.HTTP_204_NO_CONTENT)


@extend_schema(
    tags=["Editor"],
    summary="Upload an image for the active draft",
    description=(
        "Uploads an image (PNG, JPEG, GIF, WebP or SVG, max 8 MB) and returns "
        "a permanent URL that can be embedded in the draft's rich-text content."
    ),
    request={
        "multipart/form-data": {
            "type": "object",
            "properties": {"image": {"type": "string", "format": "binary"}},
            "required": ["image"],
        }
    },
    responses={
        201: DraftImageSerializer,
        400: OpenApiResponse(
            description="Missing file, unsupported content type, or file too large (max 8 MB)."
        ),
    },
)
class ActiveDraftImageUploadView(APIView):
    """POST multipart image -> returns a permanent URL to embed."""

    permission_classes = [permissions.IsAuthenticated]
    parser_classes = [parsers.MultiPartParser, parsers.FormParser]
    serializer_class = DraftImageSerializer

    ALLOWED_CONTENT_TYPES = {"image/png", "image/jpeg", "image/gif", "image/webp", "image/svg+xml"}
    MAX_SIZE_BYTES = 8 * 1024 * 1024  # 8 MB

    def post(self, request):
        upload = request.FILES.get("image")
        if upload is None:
            return Response(
                {"detail": "No file provided under the 'image' field."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if upload.content_type not in self.ALLOWED_CONTENT_TYPES:
            return Response(
                {"detail": f"Unsupported image type: {upload.content_type}."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if upload.size > self.MAX_SIZE_BYTES:
            return Response(
                {"detail": "Image too large (max 8 MB)."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        image = DraftImage.objects.create(owner=request.user, image=upload)
        return Response(
            DraftImageSerializer(image, context={"request": request}).data,
            status=status.HTTP_201_CREATED,
        )
