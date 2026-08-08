from unittest.mock import Mock, patch

import requests

from core.services.whatsapp_webhook import download_whatsapp_media, verify_webhook_signature


class TestDownloadWhatsAppMedia:
    @patch("core.services.whatsapp_webhook.requests.get")
    def test_downloads_media_successfully(self, mock_get, settings):
        settings.WHATSAPP_ACCESS_TOKEN = "test_token"

        meta_response = Mock()
        meta_response.json.return_value = {
            "url": "https://lookaside.fbsbx.com/fake-media-url",
            "mime_type": "audio/ogg",
        }
        meta_response.raise_for_status = Mock()

        content_response = Mock()
        content_response.content = b"fake-audio-bytes"
        content_response.raise_for_status = Mock()

        mock_get.side_effect = [meta_response, content_response]

        file_bytes, filename, mime_type = download_whatsapp_media("wamid.abc123")

        assert file_bytes == b"fake-audio-bytes"
        assert filename == "wamid.abc123.ogg"
        assert mime_type == "audio/ogg"
        assert mock_get.call_count == 2
        # First call: fetch metadata (real URL + mime_type)
        first_call_url = mock_get.call_args_list[0].args[0]
        assert "wamid.abc123" in first_call_url
        # Second call: download the binary content from the real URL
        second_call_url = mock_get.call_args_list[1].args[0]
        assert second_call_url == "https://lookaside.fbsbx.com/fake-media-url"

    @patch("core.services.whatsapp_webhook.requests.get")
    def test_returns_none_when_meta_metadata_call_fails(self, mock_get, settings):
        settings.WHATSAPP_ACCESS_TOKEN = "test_token"
        mock_get.side_effect = requests.RequestException("timeout")

        file_bytes, filename, mime_type = download_whatsapp_media("wamid.abc123")

        assert (file_bytes, filename, mime_type) == (None, None, None)

    @patch("core.services.whatsapp_webhook.requests.get")
    def test_returns_none_when_content_download_fails(self, mock_get, settings):
        settings.WHATSAPP_ACCESS_TOKEN = "test_token"

        meta_response = Mock()
        meta_response.json.return_value = {
            "url": "https://lookaside.fbsbx.com/fake-media-url",
            "mime_type": "audio/ogg",
        }
        meta_response.raise_for_status = Mock()

        mock_get.side_effect = [meta_response, requests.RequestException("expired")]

        result = download_whatsapp_media("wamid.abc123")

        assert result == (None, None, None)

    @patch("core.services.whatsapp_webhook.requests.get")
    def test_returns_none_when_meta_response_missing_url(self, mock_get, settings):
        """Malformed Meta response (missing 'url' key): must never raise KeyError."""
        settings.WHATSAPP_ACCESS_TOKEN = "test_token"

        meta_response = Mock()
        meta_response.json.return_value = {"mime_type": "audio/ogg"}
        meta_response.raise_for_status = Mock()
        mock_get.side_effect = [meta_response]

        result = download_whatsapp_media("wamid.abc123")

        assert result == (None, None, None)


class TestVerifyWebhookSignatureMissingHeader:
    def test_missing_signature_header_is_rejected(self, settings):
        """Covers the case where Meta (or a third party) calls the webhook with
        no X-Hub-Signature-256 header at all, distinct from the 'signature
        present but wrong' case already tested in test_whatsapp_webhook.py."""
        settings.WHATSAPP_APP_SECRET = "mon_secret_meta"

        assert verify_webhook_signature(b'{"some": "payload"}', None) is False

    def test_signature_header_without_sha256_prefix_is_rejected(self, settings):
        settings.WHATSAPP_APP_SECRET = "mon_secret_meta"

        assert verify_webhook_signature(b'{"some": "payload"}', "md5=abcdef") is False
