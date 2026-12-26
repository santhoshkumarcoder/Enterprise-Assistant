"""Embeddings adapter (spec 8.2, 8.5). The real adapter calls the configured OpenAI
embedding model; FakeEmbeddings is a deterministic, network-free stand-in for tests."""
import hashlib
from typing import Protocol


class Embeddings(Protocol):
    def embed_documents(self, texts: list[str]) -> list[list[float]]: ...

    def embed_query(self, text: str) -> list[float]: ...


class OpenAIEmbeddings:
    def __init__(self, model: str):
        from langchain_openai import OpenAIEmbeddings as _OpenAIEmbeddings

        self._client = _OpenAIEmbeddings(model=model)

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return self._client.embed_documents(texts)

    def embed_query(self, text: str) -> list[float]:
        return self._client.embed_query(text)


class FakeEmbeddings:
    """Bag-of-words hashing: deterministic, and shared vocabulary scores higher, so
    similarity search behaves meaningfully in tests without calling any API."""

    def __init__(self, dimensions: int = 64):
        self.dimensions = dimensions

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return [self.embed_query(t) for t in texts]

    def embed_query(self, text: str) -> list[float]:
        vector = [0.0] * self.dimensions
        for word in text.lower().split():
            bucket = int(hashlib.md5(word.encode()).hexdigest(), 16) % self.dimensions
            vector[bucket] += 1.0
        norm = sum(v * v for v in vector) ** 0.5
        return [v / norm for v in vector] if norm else vector
