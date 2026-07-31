import zipfile

from django.core.files.base import ContentFile
from rest_framework import serializers, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.clients.models import Project
from core.services.pipeline import launch_processing_pipeline
from core.services.whatsapp_export_parser import parse_whatsapp_export

from .models import Deposit
from .serializers import DepositSerializer


class DepositViewSet(viewsets.ModelViewSet):
    serializer_class = DepositSerializer

    def get_queryset(self):
        return Deposit.objects.filter(project__owner=self.request.user)

    def perform_create(self, serializer):
        deposit = serializer.save()
        launch_processing_pipeline(deposit.id)

    @action(detail=False, methods=["post"], url_path="import-whatsapp")
    def import_whatsapp(self, request):
        """POST multipart {project, file(.zip)} -> decoupe l'export WhatsApp
        en depots exploitables (jour 5 de la feuille de route)."""
        project_id = request.data.get("project")
        zip_file = request.data.get("file")

        if not project_id or not zip_file:
            return Response(
                {"detail": "Les champs 'project' et 'file' sont obligatoires."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Meme principe de securite que pour le champ project ailleurs :
        # jamais confiance a un id fourni par le client sans verifier la
        # propriete (protection IDOR).
        project = Project.objects.filter(id=project_id, owner=request.user).first()
        if project is None:
            return Response(
                {"project": "Projet introuvable ou non autorise."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if not zip_file.name.lower().endswith(".zip"):
            return Response(
                {"file": "Seul un export WhatsApp au format .zip est accepte."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            parsed = parse_whatsapp_export(zip_file)
        except (zipfile.BadZipFile, ValueError) as exc:
            return Response({"file": str(exc)}, status=status.HTTP_400_BAD_REQUEST)

        created_deposits = []

        if parsed.text_messages:
            conversation_text = "\n".join(
                f"[{m.timestamp}] {m.sender}: {m.text}" for m in parsed.text_messages
            )
            text_deposit = Deposit.objects.create(
                project=project,
                source_type=Deposit.SourceType.WHATSAPP_EXPORT,
                raw_text=conversation_text,
            )
            created_deposits.append(text_deposit)
            launch_processing_pipeline(text_deposit.id)

        zip_file.seek(0)
        with zipfile.ZipFile(zip_file) as archive:
            for msg in parsed.media_messages:
                from core.services.whatsapp_export_parser import classify_extension

                category = classify_extension(msg.attachment_filename)
                source_type = (
                    Deposit.SourceType.AUDIO if category == "audio" else Deposit.SourceType.VIDEO
                )
                file_bytes = archive.read(msg.attachment_filename)
                media_deposit = Deposit.objects.create(
                    project=project,
                    source_type=source_type,
                    raw_text=f"[{msg.timestamp}] {msg.sender}",
                )
                media_deposit.file.save(
                    msg.attachment_filename.rsplit("/", 1)[-1],
                    ContentFile(file_bytes),
                    save=True,
                )
                created_deposits.append(media_deposit)
                launch_processing_pipeline(media_deposit.id)

        serialized = DepositSerializer(
            created_deposits, many=True, context={"request": request}
        ).data
        return Response(
            {
                "deposits_created": serialized,
                "text_deposits_count": 1 if parsed.text_messages else 0,
                "media_deposits_count": len(parsed.media_messages),
                "skipped_attachments": parsed.skipped_attachments,
                "missing_attachments": parsed.missing_attachments,
            },
            status=status.HTTP_201_CREATED,
        )
