"""Uploaded course files in Cloud Storage: the original and the extracted text, side by side."""

from __future__ import annotations

import asyncio

from google.auth.credentials import AnonymousCredentials
from google.cloud import storage  # type: ignore[attr-defined]


class MaterialStore:
    def __init__(self, project: str, bucket: str, endpoint: str) -> None:
        options = {"api_endpoint": endpoint} if endpoint else None
        credentials = AnonymousCredentials() if endpoint else None
        self._client = storage.Client(project=project, credentials=credentials, client_options=options)
        self._bucket_name = bucket

    async def ensure_bucket(self) -> None:
        def create() -> None:
            if not self._client.bucket(self._bucket_name).exists():
                self._client.create_bucket(self._bucket_name)

        await asyncio.to_thread(create)

    async def put(self, path: str, data: bytes, content_type: str) -> str:
        blob = self._client.bucket(self._bucket_name).blob(path)
        await asyncio.to_thread(blob.upload_from_string, data, content_type=content_type)
        return f"gs://{self._bucket_name}/{path}"

    async def get(self, path: str) -> bytes:
        blob = self._client.bucket(self._bucket_name).blob(path)
        return await asyncio.to_thread(blob.download_as_bytes)
