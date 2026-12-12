"""Omborga — hub uchun qisqa xulosa."""

from __future__ import annotations

from typing import Any

def compact_session_summary(sess: dict[str, Any]) -> str:
    trips = len(sess.get("trips") or [])
    return f"Reys {trips}"
