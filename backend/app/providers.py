import hashlib
import math
import re
from functools import lru_cache

from openai import AzureOpenAI, OpenAI

from backend.app.config import settings


def words(text: str) -> list[str]:
    stop = {"the", "a", "an", "is", "are", "of", "to", "and", "for", "i", "my", "what", "how", "do", "can"}
    return [w for w in re.findall(r"[a-z0-9]+", text.lower()) if w not in stop]


@lru_cache(maxsize=10000)
def local_vector(text: str) -> tuple[float, ...]:
    """Offline lexical feature hashing, explicitly not a semantic model."""
    vector = [0.0] * 256
    for word in words(text):
        value = int.from_bytes(hashlib.sha256(word.encode()).digest()[:4], "big")
        vector[value % 256] += 1
    norm = math.sqrt(sum(x * x for x in vector)) or 1
    return tuple(x / norm for x in vector)


def client() -> OpenAI:
    if settings.llm_provider == "azure":
        return AzureOpenAI(azure_endpoint=settings.azure_endpoint, api_key=settings.llm_api_key,
                           api_version=settings.azure_api_version, timeout=30, max_retries=2)
    return OpenAI(base_url=settings.llm_base_url, api_key=settings.llm_api_key or "ollama",
                  timeout=30, max_retries=2)


def embed(texts: list[str]) -> list[list[float]]:
    if settings.embedding_provider == "local":
        return [list(local_vector(text)) for text in texts]
    if settings.embedding_dimensions != 256:
        raise ValueError("This index requires 256 dimensions; migrate before changing dimensions")
    response = client().embeddings.create(model=settings.embedding_model, input=texts, dimensions=256)
    vectors = [item.embedding for item in sorted(response.data, key=lambda item: item.index)]
    if len(vectors) != len(texts) or any(len(v) != 256 for v in vectors):
        raise ValueError("Embedding provider returned incompatible vectors")
    return vectors
