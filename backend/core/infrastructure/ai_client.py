"""
AI clients (Groq and Gemini). Common interface so the provider can be
swapped without touching the rest of the code (the whole point of the
infrastructure layer).
"""

from abc import ABC, abstractmethod

from django.conf import settings


class TranscriptionClient(ABC):
    @abstractmethod
    def transcribe(self, file_path: str) -> str:
        """Returns the text transcription of an audio/video file."""


class TextGenerationClient(ABC):
    @abstractmethod
    def generate_structured(self, prompt: str, schema_hint: str) -> dict:
        """Returns a structured dict from a prompt (JSON output requested from the model)."""


class GroqTranscriptionClient(TranscriptionClient):
    """Whisper large-v3 via Groq - fast, generous free tier."""

    def transcribe(self, file_path: str) -> str:
        from groq import Groq

        client = Groq(api_key=settings.GROQ_API_KEY)
        with open(file_path, "rb") as f:
            result = client.audio.transcriptions.create(file=f, model="whisper-large-v3")
        return result.text


class GroqTextClient(TextGenerationClient):
    def generate_structured(self, prompt: str, schema_hint: str) -> dict:
        from groq import Groq

        client = Groq(api_key=settings.GROQ_API_KEY)
        response = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[
                {
                    "role": "system",
                    "content": f"Respond only with valid JSON. Structure: {schema_hint}",
                   },
                {"role": "user", "content": prompt},
            ],
            response_format={"type": "json_object"},
        )
        import json

        return json.loads(response.choices[0].message.content)


class GeminiMultimodalClient(TranscriptionClient, TextGenerationClient):
    """
    Gemini can process audio/video natively in a single request (multimodal),
    as an alternative to the Groq pipeline (separate Whisper step).
    """

    def transcribe(self, file_path: str) -> str:
        import google.generativeai as genai

        genai.configure(api_key=settings.GEMINI_API_KEY)
        model = genai.GenerativeModel("gemini-2.0-flash")
        uploaded = genai.upload_file(file_path)
        response = model.generate_content([uploaded, "Transcribe this content in full."])
        return response.text

    def generate_structured(self, prompt: str, schema_hint: str) -> dict:
        import json

        import google.generativeai as genai

        genai.configure(api_key=settings.GEMINI_API_KEY)
        model = genai.GenerativeModel(
            "gemini-2.0-flash",
            generation_config={"response_mime_type": "application/json"},
        )
        response = model.generate_content(f"{prompt}\n\nExpected JSON structure: {schema_hint}")
        return json.loads(response.text)


def get_default_transcription_client() -> TranscriptionClient:
    return GroqTranscriptionClient()


def get_default_text_client() -> TextGenerationClient:
    return GroqTextClient()
