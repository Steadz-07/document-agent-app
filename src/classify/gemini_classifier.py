"""Call Gemini to classify one document's text."""
from google import genai
from google.genai import types
from pydantic import BaseModel, Field

from src.classify.labels import build_prompt


class ClassificationResponse(BaseModel):
    label: str = Field(description="One label from the allowed list")
    confidence: float = Field(description="Confidence between 0 and 1")
    reason: str = Field(description="One short sentence explaining the choice")


def make_client(api_key: str) -> genai.Client:
    return genai.Client(api_key=api_key)


def classify_text(client: genai.Client, document_text: str, model: str) -> dict:
    response = client.models.generate_content(
        model=model,
        contents=build_prompt(document_text),
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=ClassificationResponse,
        ),
    )
    parsed = ClassificationResponse.model_validate_json(response.text)
    return {
        "label": parsed.label,
        "confidence": parsed.confidence,
        "reason": parsed.reason,
    }
