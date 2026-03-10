from litellm import embedding
from apps.api.config import settings

def generate_embedding(text: str) -> list[float]:
    response = embedding(
        model="text-embedding-3-small",
        input=[text],
        api_key=settings.OPENAI_API_KEY
    )
    return response["data"][0]["embedding"]