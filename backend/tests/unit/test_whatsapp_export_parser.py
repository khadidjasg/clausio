import io
import zipfile

from core.services.whatsapp_export_parser import (
    classify_extension,
    parse_chat_text,
    parse_whatsapp_export,
)

ANDROID_CHAT = """12/01/2026, 09:15 - Alice: Hey, are we still meeting for the project?
12/01/2026, 09:17 - Bob: Yes! Let's say 3pm
12/01/2026, 09:18 - Alice: Great, I'll send you the brief
Over several
lines this time
12/01/2026, 09:20 - Bob: IMG-20260112-WA0001.jpg (file attached)
12/01/2026, 09:22 - Alice: 00000001-AUDIO-2026-01-12-09-22-03.opus (file attached)
12/01/2026, 09:25 - Bob: <Media omitted>
"""

IOS_CHAT = """[12/01/2026, 09:15:32] Alice: Hey, are we still meeting up?
[12/01/2026, 09:17:01] Bob: <attached: 00000001-VIDEO-2026-01-12-09-17-01.mp4>
"""


class TestParseChatText:
    def test_parses_simple_text_messages(self):
        messages = parse_chat_text(ANDROID_CHAT)
        text_only = [m for m in messages if m.attachment_filename is None]
        assert len(text_only) >= 2
        assert text_only[0].sender == "Alice"
        assert "still meeting" in text_only[0].text

    def test_merges_multiline_message_continuation(self):
        messages = parse_chat_text(ANDROID_CHAT)
        brief_message = next(m for m in messages if "brief" in m.text)
        assert "Over several" in brief_message.text
        assert "lines this time" in brief_message.text

    def test_detects_android_style_attachment(self):
        messages = parse_chat_text(ANDROID_CHAT)
        image_msg = next(m for m in messages if m.attachment_filename == "IMG-20260112-WA0001.jpg")
        assert image_msg.sender == "Bob"

    def test_detects_ios_style_attachment(self):
        messages = parse_chat_text(IOS_CHAT)
        video_msg = next(
            m for m in messages if m.attachment_filename == "00000001-VIDEO-2026-01-12-09-17-01.mp4"
        )
        assert video_msg.sender == "Bob"

    def test_media_omitted_placeholder_has_no_attachment(self):
        messages = parse_chat_text(ANDROID_CHAT)
        omitted = next(m for m in messages if "Media omitted" in m.text)
        assert omitted.attachment_filename is None


class TestClassifyExtension:
    def test_opus_is_audio(self):
        assert classify_extension("voice.opus") == "audio"

    def test_mp4_is_video(self):
        assert classify_extension("clip.mp4") == "video"

    def test_jpg_is_unsupported(self):
        assert classify_extension("photo.jpg") == "unsupported"

    def test_pdf_is_unsupported(self):
        assert classify_extension("contract.pdf") == "unsupported"


def _build_test_zip(chat_text: str, media_files: dict[str, bytes]) -> io.BytesIO:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("_chat.txt", chat_text)
        for name, content in media_files.items():
            archive.writestr(name, content)
    buffer.seek(0)
    return buffer


class TestParseWhatsappExport:
    def test_full_export_with_text_and_media(self):
        zip_buffer = _build_test_zip(
            ANDROID_CHAT,
            {
                "IMG-20260112-WA0001.jpg": b"fake-image-bytes",
                "00000001-AUDIO-2026-01-12-09-22-03.opus": b"fake-audio-bytes",
            },
        )
        result = parse_whatsapp_export(zip_buffer)

        assert len(result.text_messages) >= 2
        assert len(result.media_messages) == 1  # only audio is supported
        assert result.media_messages[0].attachment_filename.endswith(".opus")
        assert "IMG-20260112-WA0001.jpg" in result.skipped_attachments  # image unsupported

    def test_attachment_referenced_but_missing_from_zip(self):
        zip_buffer = _build_test_zip(ANDROID_CHAT, {})  # no media actually present
        result = parse_whatsapp_export(zip_buffer)

        assert "IMG-20260112-WA0001.jpg" in result.missing_attachments
        assert "00000001-AUDIO-2026-01-12-09-22-03.opus" in result.missing_attachments

    def test_raises_on_zip_without_txt_file(self):
        buffer = io.BytesIO()
        with zipfile.ZipFile(buffer, "w") as archive:
            archive.writestr("photo.jpg", b"not a valid export")
        buffer.seek(0)

        import pytest

        with pytest.raises(ValueError):
            parse_whatsapp_export(buffer)
