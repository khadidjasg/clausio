"""
Parses WhatsApp chat exports (.zip). Handles Android and iOS formats:
- Android: "12/01/2026, 09:15 - Alice: message"
- iOS:     "[12/01/2026, 09:15:32] Alice: message"
- Attachments: "IMG.jpg (file attached)" or "<attached: IMG.jpg>"
- Missing media: "<Media omitted>"
"""

import re
import zipfile
from dataclasses import dataclass, field

# Supported by the transcription pipeline. Unsupported types are reported
# in the response rather than silently dropped.
AUDIO_EXTENSIONS = {".opus", ".mp3", ".m4a", ".ogg", ".aac", ".flac"}
VIDEO_EXTENSIONS = {".mp4", ".mov", ".webm", ".mkv"}

# Matches a message start line (the two most common WhatsApp formats).
_MESSAGE_LINE_RE = re.compile(
    r"^\u200e?\[?(?P<date>\d{1,2}[/.]\d{1,2}[/.]\d{2,4}),\s*"
    r"(?P<time>\d{1,2}:\d{2}(?::\d{2})?(?:\s?[AaPp][Mm])?)\]?\s*[-\u2013]?\s*"
    r"(?P<sender>[^:]{1,60}):\s*(?P<text>.*)$"
)

# Matches an attachment reference inside a message's text.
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
    # Unsupported type (e.g. image, PDF).
    skipped_attachments: list[str] = field(default_factory=list)
    # Referenced but absent from the zip.
    missing_attachments: list[str] = field(default_factory=list)


def parse_chat_text(raw_text: str) -> list[ParsedMessage]:
    """Splits _chat.txt into messages. Non-timestamped lines are
    continuations of the previous message."""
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
            # Continuation of the previous message (multi-line)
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
    """Classifies messages into plain text, usable media, and
    skipped/missing attachments."""
    result = ParseResult()

    with zipfile.ZipFile(zip_file) as archive:
        names = archive.namelist()
        txt_names = [n for n in names if n.lower().endswith(".txt")]
        if not txt_names:
            raise ValueError("No .txt file found in the archive (invalid WhatsApp export).")

        chat_content = archive.read(txt_names[0]).decode("utf-8", errors="replace")
        messages = parse_chat_text(chat_content)

        for msg in messages:
            if msg.attachment_filename is None:
                if msg.text and msg.text != "<Media omitted>":
                    result.text_messages.append(msg)
                continue

            # Exact match first, then suffix match (handles path variations).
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

            msg.attachment_filename = real_name  # exact path in the zip, for extraction
            result.media_messages.append(msg)

    return result
