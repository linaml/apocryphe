"""
populate_ai_pool.py — Pré-génère les pastiches IA dans ai_passages.

Usage :
    python populate_ai_pool.py                          # défauts
    python populate_ai_pool.py --limit 10 --mode phrase
    python populate_ai_pool.py --author Flaubert --target 3
    python populate_ai_pool.py --sleep 3.0 --limit 50
"""

from __future__ import annotations

import argparse
import time

import groq as groq_module

import database as db
from excerpt_generator import generate_excerpt


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(
        description="Pré-génère les pastiches IA pour le jeu Apocryphe"
    )
    p.add_argument("--target", type=int, default=1,
                   help="Nombre de pastiches IA souhaités par passage canon (défaut 1)")
    p.add_argument("--limit",  type=int, default=30,
                   help="Nombre max de générations par exécution (défaut 30)")
    p.add_argument("--mode",   type=str, default=None,
                   choices=["phrase", "paragraphe", "extrait"],
                   help="Filtrer sur un mode")
    p.add_argument("--author", type=str, default=None,
                   help="Filtrer sur un auteur (correspondance partielle)")
    p.add_argument("--sleep",  type=float, default=2.5,
                   help="Pause en secondes entre deux appels API (défaut 2.5)")
    return p.parse_args()


def run(args: argparse.Namespace) -> None:
    db.init_db()

    candidates = db.get_canon_needing_ai(
        target_per_canon=args.target,
        mode=args.mode,
        author=args.author,
        limit=args.limit,
    )

    if not candidates:
        print("[pool] Aucun passage canon ne nécessite de pastiche IA.")
        db.get_stats()
        return

    print(f"[pool] {len(candidates)} passage(s) à traiter "
          f"(target={args.target}, limit={args.limit})\n")

    ok = 0
    skipped = 0
    failed = 0

    for i, canon in enumerate(candidates, 1):
        author    = canon["author"]
        mode      = canon["mode"]
        theme     = canon["theme"]
        canon_id  = canon["canon_id"]
        canon_text = canon["text"]

        label = f"[{i}/{len(candidates)}] {author} ({mode} / {theme})"

        # Nombre de pastiches déjà présents pour ce passage
        already = canon.get("ai_count", 0)
        needed  = args.target - already

        for _ in range(needed):
            backoff = 30
            while True:
                try:
                    result = generate_excerpt(
                        auteur=author,
                        theme=theme,
                        mode=mode,
                        canon_text=canon_text,
                    )
                    break
                except groq_module.RateLimitError as e:
                    print(f"  [rate limit] {e} — attente {backoff}s…")
                    time.sleep(backoff)
                    backoff = min(backoff * 2, 120)
                except Exception as e:
                    print(f"  [erreur API] {e}")
                    failed += 1
                    result = {"valid": False, "text": "", "quality_check": {"issues": [str(e)], "word_count": 0}}
                    break

            if not result["valid"] or not result["text"]:
                issues = result.get("quality_check", {}).get("issues", [])
                print(f"{label} -> ÉCHEC {issues}")
                failed += 1
            else:
                wc       = result["quality_check"]["word_count"]
                attempts = result["attempts"]
                db.insert_ai_passage(
                    canon_id=canon_id,
                    author=author,
                    mode=mode,
                    theme=theme,
                    text=result["text"],
                )
                print(f"{label} -> OK ({wc} mots, {attempts} tentative(s))")
                print(result["text"])
                ok += 1

            time.sleep(args.sleep)

    print(f"\n{'='*55}")
    print(f"  OK={ok}  ÉCHECS={failed}  ignorés={skipped}")
    print(f"{'='*55}")
    db.get_stats()


if __name__ == "__main__":
    run(parse_args())