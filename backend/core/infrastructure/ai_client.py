"""
Clients IA (Groq et Gemini). Interface commune pour pouvoir changer de fournisseur
sans toucher au reste du code (c'est tout l'interet de la couche infrastructure).
"""

from abc import ABC, abstractmethod

from django.conf import settings


class TranscriptionClient(ABC):
    @abstractmethod
    def transcribe(self, file_path: str) -> str:
        """Retourne la transcription texte d'un fichier audio/video."""


class TextGenerationClient(ABC):
    @abstractmethod
    def generate_structured(self, prompt: str, schema_hint: str) -> dict:
        """Retourne un dict structure a partir d'un prompt (sortie JSON demandee au modele)."""


class GroqTranscriptionClient(TranscriptionClient):
    """Whisper large-v3 via Groq - rapide, tier gratuit genereux."""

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
                    "content": f"Reponds uniquement en JSON valide. Structure : {schema_hint}",
                   },
                {"role": "user", "content": prompt},
            ],
            response_format={"type": "json_object"},
        )
        import json

        return json.loads(response.choices[0].message.content)


class GeminiMultimodalClient(TranscriptionClient, TextGenerationClient):
    """
    Gemini peut traiter audio/video nativement en une seule requete (multimodal),
    a comparer avec le pipeline Groq (Whisper separe). Interessant pour la soutenance.
    """

    def transcribe(self, file_path: str) -> str:
        import google.generativeai as genai

        genai.configure(api_key=settings.GEMINI_API_KEY)
        model = genai.GenerativeModel("gemini-2.0-flash")
        uploaded = genai.upload_file(file_path)
        response = model.generate_content([uploaded, "Transcris integralement ce contenu."])
        return response.text

    def generate_structured(self, prompt: str, schema_hint: str) -> dict:
        import json

        import google.generativeai as genai

        genai.configure(api_key=settings.GEMINI_API_KEY)
        model = genai.GenerativeModel(
            "gemini-2.0-flash",
            generation_config={"response_mime_type": "application/json"},
        )
        response = model.generate_content(f"{prompt}\n\nStructure JSON attendue : {schema_hint}")
        return json.loads(response.text)


def get_default_transcription_client() -> TranscriptionClient:
    return GroqTranscriptionClient()


def get_default_text_client() -> TextGenerationClient:
    return GroqTextClient()
