"""Call Gemini to find open items in one document's text."""
from google import genai
from google.genai import types
from pydantic import BaseModel, Field

from src.extract.open_items import build_open_prompt


class OpenItem(BaseModel):
    text: str = Field(description="The open question or unresolved item, in one sentence")
    evidence: str = Field(description="Exact sentence copied from the document")


class OpenItemsResponse(BaseModel):
    items: list[OpenItem]


def extract_open_items(client: genai.Client, document_text: str, model: str) -> dict:
    response = client.models.generate_content(
        model=model,
        contents=build_open_prompt(document_text),
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=OpenItemsResponse,
        ),
    )
    parsed = OpenItemsResponse.model_validate_json(response.text)
    return {"items": [item.model_dump() for item in parsed.items]}
