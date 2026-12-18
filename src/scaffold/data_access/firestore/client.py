"""Build the Firestore client; the emulator is used when ``FIRESTORE_EMULATOR_HOST`` is set."""

from __future__ import annotations

import os

from google.cloud import firestore


def build_firestore(project: str, emulator_host: str) -> firestore.AsyncClient:
    if emulator_host:
        os.environ["FIRESTORE_EMULATOR_HOST"] = emulator_host
    return firestore.AsyncClient(project=project)
