# quick_check.py
import database as db

for _ in range(82):
    round = db.get_game_round(mode="phrase")
    if not round:
        break
    print("=" * 60)
    print(f"{round['author']} — {round['book_title']} ({round['century']})")
    print(f"thème : {round['theme']} | {round['word_count']} mots")
    print(f"\n[CANON]\n{round['canon_text']}")
    print(f"\n[IA]\n{round['ai_text']}")
    print()