"""
app.py - Backend FastAPI pour Apocryphe.
A lancer avec : uvicorn app:app --reload
"""

from __future__ import annotations

import hashlib
import hmac
import json
import os
import secrets
import threading
import time
from pathlib import Path

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

import database as db

# ---------------------------------------------------------------------------
# Config
# ---------------------------------------------------------------------------

SECRET_KEY = os.getenv("APOCRYPHE_SECRET", secrets.token_hex(32))
ROUND_TTL = 3600          # secondes avant qu'un round expire
AI_LOW_THRESHOLD = 10     # seuil de déclenchement de la génération asynchrone
STATIC_DIR = Path("dist") # dossier buildé par `pnpm build`

app = FastAPI(title="Apocryphe API", docs_url=None, redoc_url=None)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)

# ---------------------------------------------------------------------------
# Store de rounds en mémoire (roundId → answer)
# Léger, pas besoin de Redis pour ce volume.
# ---------------------------------------------------------------------------

_rounds: dict[str, dict] = {}  # roundId → {real_side, canon_id, ai_id, expires_at}
_rounds_lock = threading.Lock()


def _sign(round_id: str) -> str:
    return hmac.new(SECRET_KEY.encode(), round_id.encode(), hashlib.sha256).hexdigest()


def _create_round(canon: dict, ai: dict) -> dict:
    """Crée un round, assigne aléatoirement canon/IA à gauche/droite."""
    round_id = secrets.token_urlsafe(16)
    real_side = "left" if secrets.randbelow(2) == 0 else "right"

    if real_side == "left":
        left_text, right_text = canon["text"], ai["text"]
    else:
        left_text, right_text = ai["text"], canon["text"]

    payload = {
        "real_side": real_side,
        "canon_id": canon["id"],
        "ai_id": ai["id"],
        "author": canon["author"],
        "title": canon["book_title"],
        "year": canon["year"],
        "expires_at": time.time() + ROUND_TTL,
    }

    with _rounds_lock:
        _rounds[round_id] = payload
        # Nettoyage opportuniste des rounds expirés
        expired = [k for k, v in _rounds.items() if v["expires_at"] < time.time()]
        for k in expired:
            del _rounds[k]

    return {
        "roundId": round_id,
        "left": left_text,
        "right": right_text,
    }


# ---------------------------------------------------------------------------
# Génération asynchrone de pastiches (replenishment)
# ---------------------------------------------------------------------------

_generating = threading.Event()


def _replenish_ai_pool() -> None:
    """Lance en background la génération de nouveaux pastiches IA."""
    if _generating.is_set():
        return
    _generating.set()

    def _worker():
        try:
            from excerpt_generator import generate_excerpt

            candidates = db.get_canon_needing_ai(
                target_per_canon=2,
                mode="phrase",
                limit=20,
            )
            for canon in candidates:
                try:
                    result = generate_excerpt(
                        auteur=canon["author"],
                        theme=canon["theme"],
                        mode="phrase",
                        canon_text=canon["text"],
                    )
                    if result["valid"] and result["text"]:
                        db.insert_ai_passage(
                            canon_id=canon["canon_id"],
                            author=canon["author"],
                            mode="phrase",
                            theme=canon["theme"],
                            text=result["text"],
                        )
                except Exception as exc:
                    print(f"[replenish] erreur génération : {exc}")
                time.sleep(2.5)
        finally:
            _generating.clear()

    t = threading.Thread(target=_worker, daemon=True)
    t.start()


# ---------------------------------------------------------------------------
# API
# ---------------------------------------------------------------------------

@app.on_event("startup")
def startup():
    db.init_db()


@app.get("/api/round")
def get_round(exclude: str = Query(default="")):
    """
    Retourne une paire (canon phrase, pastiche IA) non vue.
    exclude = "id1,id2,..." (canon_ids déjà joués cette session)
    """
    excluded_ids: list[int] = []
    if exclude:
        try:
            excluded_ids = [int(x) for x in exclude.split(",") if x.strip()]
        except ValueError:
            pass

    # Vérification du stock IA
    with db.get_conn() as conn:
        ai_count = conn.execute(
            "SELECT COUNT(*) FROM ai_passages"
        ).fetchone()[0]

    if ai_count < AI_LOW_THRESHOLD:
        _replenish_ai_pool()

    # Récupération d'une paire
    pair = _get_phrase_pair(excluded_ids)

    if pair is None:
        # Stock IA à zéro — fallback synchrone (rare)
        try:
            pair = _get_phrase_pair([])  # on réessaie sans exclusions
        except Exception:
            pass

    if pair is None:
        raise HTTPException(503, "Aucune paire disponible pour le moment.")

    return pair


def _get_phrase_pair(excluded_canon_ids: list[int]) -> dict | None:
    """
    Sélectionne un canon_passage (phrase) + un ai_passage lié,
    en excluant les canon_ids déjà vus.
    """
    placeholders = ",".join("?" * len(excluded_canon_ids)) if excluded_canon_ids else "NULL"
    exclude_clause = f"AND cp.id NOT IN ({placeholders})" if excluded_canon_ids else ""

    query = f"""
        SELECT
            cp.id          AS id,
            cp.text        AS text,
            cp.theme,
            b.author,
            b.title        AS book_title,
            b.year,
            b.century,
            ai.id          AS ai_id,
            ai.text        AS ai_text
        FROM ai_passages ai
        JOIN canon_passages cp ON cp.id = ai.canon_id
        JOIN books b ON b.id = cp.book_id
        WHERE cp.mode = 'phrase'
        AND cp.word_count >= 12
        {exclude_clause}
        ORDER BY ai.used_count ASC, RANDOM()
        LIMIT 1
    """
    with db.get_conn() as conn:
        row = conn.execute(query, excluded_canon_ids).fetchone()
        if row is None:
            return None
        # Incrémenter used_count
        conn.execute(
            "UPDATE ai_passages SET used_count = used_count + 1 WHERE id = ?",
            (row["ai_id"],),
        )

    canon = dict(row)
    ai_text = canon.pop("ai_text")
    ai_id = canon.pop("ai_id")

    # Objet minimal pour _create_round
    ai = {"id": ai_id, "text": ai_text}
    return _create_round(canon, ai)


class VerifyPayload(BaseModel):
    roundId: str
    choice: str  # "left" | "right"


@app.post("/api/verify")
def verify(payload: VerifyPayload):
    if payload.choice not in ("left", "right"):
        raise HTTPException(400, "choice doit être 'left' ou 'right'")

    with _rounds_lock:
        round_data = _rounds.get(payload.roundId)

    if round_data is None:
        raise HTTPException(404, "Round introuvable ou expiré.")

    if round_data["expires_at"] < time.time():
        with _rounds_lock:
            _rounds.pop(payload.roundId, None)
        raise HTTPException(410, "Round expiré.")

    correct = payload.choice == round_data["real_side"]

    return {
        "correct": correct,
        "realSide": round_data["real_side"],
        "source": {
            "author": round_data["author"],
            "title": round_data["title"],
            "year": round_data["year"],
        },
    }


@app.get("/api/stats")
def stats():
    with db.get_conn() as conn:
        books = conn.execute("SELECT COUNT(*) FROM books").fetchone()[0]
        canon = conn.execute(
            "SELECT COUNT(*) FROM canon_passages WHERE mode = 'phrase'"
        ).fetchone()[0]
        ai = conn.execute("SELECT COUNT(*) FROM ai_passages").fetchone()[0]
    return {"books": books, "canon_phrases": canon, "ai_passages": ai}


# ---------------------------------------------------------------------------
# Servir le frontend buildé (prod)
# ---------------------------------------------------------------------------

if STATIC_DIR.exists():
    app.mount("/assets", StaticFiles(directory=STATIC_DIR / "assets"), name="assets")

    @app.get("/favicon.png")
    def favicon():
        return FileResponse(STATIC_DIR / "favicon.png")

    @app.get("/{full_path:path}")
    def spa_fallback(full_path: str):
        return FileResponse(STATIC_DIR / "index.html")