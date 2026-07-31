"""
Parsing d'un export de conversation WhatsApp (.zip "Exporter la discussion").

Format reel d'un export WhatsApp (verifie sur la doc officielle et plusieurs
exports reels) :
- un fichier .txt a la racine (souvent nomme "_chat.txt" ou
  "WhatsApp Chat with X.txt" selon la plateforme/langue)
- les medias (audio .opus, images, videos, documents) a cote, avec leur nom
  de fichier original
- chaque ligne de message suit un des deux formats principaux :
    Android : "12/01/2026, 09:15 - Alice: Salut, on se voit toujours ?"
    iOS     : "[12/01/2026, 09:15:32] Alice: Salut, on se voit toujours ?"
- une piece jointe apparait dans le texte comme :
    Android : "IMG-20260112-WA0001.jpg (file attached)"
    iOS     : "<attached: IMG-20260112-WA0001.jpg>"
    Sans media exporte : "<Media omitted>" (aucun fichier correspondant dans le zip)
"""

import re
import zipfile
from dataclasses import dataclass, field

# Extensions supportees par le pipeline IA existant (transcription Groq/Gemini).
# Les images, PDF et .vcf sont ignores : le pipeline ne sait pas encore les
# traiter (transparence : on le signale dans la reponse plutot que de les
# perdre silencieusement).
AUDIO_EXTENSIONS = {".opus", ".mp3", ".m4a", ".ogg", ".aac", ".flac"}
VIDEO_EXTENSIONS = {".mp4", ".mov", ".webm", ".mkv"}

# Repere une ligne de debut de message (les deux formats WhatsApp les plus courants).
_MESSAGE_LINE_RE = re.compile(
    r"^\u200e?\[?(?P<date>\d{1,2}[/.]\d{1,2}[/.]\d{2,4}),\s*"
    r"(?P<time>\d{1,2}:\d{2}(?::\d{2})?(?:\s?[AaPp][Mm])?)\]?\s*[-\u2013]?\s*"
    r"(?P<sender>[^:]{1,60}):\s*(?P<text>.*)$"
)

# Repere une reference de piece jointe a l'interieur du texte d'un message.
_ATTACHMENT_RE = re.compile(
    r"(?:<attached:\s*(?P<name1>[^>]+)>)"
    r"|(?P<name2>[\w.\- ]+\.\w{2,5})\s*\(file attached\)",
    re.IGNORECASE,
)


@dataclass
class ParsedMessage:
    sender: str
    timestamp: str
    text: str
    attachment_filename: str | None = None


@dataclass
class ParseResult:
    text_messages: list[ParsedMessage] = field(default_factory=list)
    media_messages: list[ParsedMessage] = field(default_factory=list)
    skipped_attachments: list[str] = field(default_factory=list)  # trouves mais type non supporte
    missing_attachments: list[str] = field(default_factory=list)  # references mais absents du zip


def parse_chat_text(raw_text: str) -> list[ParsedMessage]:
    """Decoupe le contenu de _chat.txt en messages. Les lignes qui ne
    commencent pas par un horodatage sont des continuations du message
    precedent (retour a la ligne dans un long message)."""
    messages: list[ParsedMessage] = []

    for line in raw_text.splitlines():
        line = line.strip("\ufeff").rstrip()
        if not line:
            continue

        match = _MESSAGE_LINE_RE.match(line)
        if match:
            attachment_match = _ATTACHMENT_RE.search(match.group("text"))
            attachment_filename = None
            if attachment_match:
                attachment_filename = (
                    attachment_match.group("name1") or attachment_match.group("name2")
                ).strip()

            messages.append(
                ParsedMessage(
                    sender=match.group("sender").strip(),
                    timestamp=f"{match.group('date')} {match.group('time')}",
                    text=match.group("text").strip(),
                    attachment_filename=attachment_filename,
                )
            )
        elif messages:
            # Continuation du message precedent (multi-lignes)
            messages[-1].text += "\n" + line

    return messages


def classify_extension(filename: str) -> str:
    extension = "." + filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    if extension in AUDIO_EXTENSIONS:
        return "audio"
    if extension in VIDEO_EXTENSIONS:
        return "video"
    return "unsupported"


def parse_whatsapp_export(zip_file) -> ParseResult:
    """Point d'entree principal : prend un fichier .zip (objet file-like) et
    retourne les messages classes en texte pur / medias exploitables /
    pieces jointes ignorees ou manquantes."""
    result = ParseResult()

    with zipfile.ZipFile(zip_file) as archive:
        names = archive.namelist()
        txt_names = [n for n in names if n.lower().endswith(".txt")]
        if not txt_names:
            raise ValueError("Aucun fichier .txt trouve dans l'archive (export WhatsApp invalide).")

        chat_content = archive.read(txt_names[0]).decode("utf-8", errors="replace")
        messages = parse_chat_text(chat_content)

        for msg in messages:
            if msg.attachment_filename is None:
                if msg.text and msg.text != "<Media omitted>":
                    result.text_messages.append(msg)
                continue

            # Le nom peut differer legerement (espaces normalises) : on
            # cherche une correspondance exacte puis, a defaut, par suffixe.
            real_name = next(
                (n for n in names if n == msg.attachment_filename or n.endswith(
                    "/" + msg.attachment_filename
                )),
                None,
            )
            if real_name is None:
                result.missing_attachments.append(msg.attachment_filename)
                continue

            category = classify_extension(msg.attachment_filename)
            if category == "unsupported":
                result.skipped_attachments.append(msg.attachment_filename)
                continue

            msg.attachment_filename = real_name  # chemin exact dans le zip, pour extraction
            result.media_messages.append(msg)

    return result
