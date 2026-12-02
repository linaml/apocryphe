"""
database.py — Couche persistence SQLite pour le jeu « Apocryphe ».
Base : apocryphe.db
Tables : books, canon_passages, ai_passages
"""

import re
import sqlite3
from contextlib import contextmanager
from pathlib import Path

DB_PATH = Path("apocryphe.db")

# ---------------------------------------------------------------------------
# Inférence de thème par word-matching
# ---------------------------------------------------------------------------

THEME_KEYWORDS: dict[str, list[str]] = {
    "interieur_bourgeois": [
        "chambre", "salon", "cheminée", "rideau", "meuble", "table", "fauteuil",
        "canapé", "buffet", "armoire", "fenêtre", "parquet", "tapisserie", "lustre",
        "escalier", "corridor", "couloir", "antichambre", "bibliothèque", "pendule",
        "vitrine", "boiserie", "placard", "escalier", "palier", "appartement",
        "intérieur", "pièce", "mur", "plafond", "sol", "tapis", "miroir", "lampe",
    ],
    "portrait_physique": [
        "visage", "regard", "yeux", "cheveux", "front", "bouche", "lèvres", "nez",
        "teint", "taille", "silhouette", "allure", "figure", "traits", "peau",
        "mains", "épaules", "corps", "sourire", "air", "mine", "physionomie",
        "expression", "manière", "port", "démarche", "regard", "beauté", "laideur",
        "vêtement", "habit", "robe", "costume", "mise", "apparence", "aspect",
    ],
    "introspection": [
        "pensée", "songeait", "réfléchissait", "sentiment", "âme", "cœur",
        "trouble", "doute", "crainte", "peur", "espoir", "désir", "souffrance",
        "tristesse", "mélancolie", "angoisse", "inquiétude", "bonheur", "malheur",
        "conscience", "souvenir", "mémoire", "rêve", "imagination", "pensai",
        "songer", "réfléchir", "méditer", "ressentir", "éprouver", "intérieur",
        "secret", "intime", "silence", "seul", "solitude", "se demandait",
    ],
    "paysage_urbain": [
        "rue", "boulevard", "trottoir", "pavé", "quartier", "ville", "maison",
        "immeuble", "façade", "enseigne", "boutique", "carrefour", "place",
        "passage", "pont", "quai", "Seine", "Paris", "lumière", "lampadaire",
        "foule", "passant", "voiture", "bruit", "bec de gaz", "réverbère",
        "asphalte", "faubourg", "mansarde", "toits", "cheminées", "usine",
    ],
    "paysage_nature": [
        "campagne", "forêt", "arbre", "feuille", "herbe", "pré", "champ",
        "rivière", "fleuve", "ruisseau", "étang", "lac", "colline", "vallée",
        "ciel", "nuage", "soleil", "lune", "vent", "pluie", "brouillard",
        "rosée", "fleur", "prairie", "bois", "sentier", "chemin", "jardin",
        "haie", "labouré", "terre", "horizon", "aube", "crépuscule", "saison",
    ],
    "scene_sociale": [
        "salon", "dîner", "repas", "table", "invité", "hôte", "conversation",
        "société", "monde", "réception", "bal", "soirée", "assemblée", "compagnie",
        "cercle", "visite", "politesse", "courtoisie", "élégance", "mondain",
        "noblesse", "bourgeoisie", "rang", "distinction", "manières", "usage",
        "bienséance", "étiquette", "discours", "bavardage", "commérage",
    ],
    "travail_misere": [
        "travail", "ouvrier", "atelier", "usine", "mine", "forge", "fatigue",
        "labeur", "peine", "misère", "pauvreté", "indigence", "faim", "froid",
        "sueur", "bras", "mains", "outil", "machine", "fumée", "bruit", "patron",
        "salaire", "journée", "tâche", "besogne", "métier", "artisan", "forge",
        "charbon", "foule", "masse", "peuple", "prolétaire", "condition", "sort",
    ],
    "attente_solitude": [
        "attendre", "attendait", "silence", "seul", "solitude", "vide",
        "immobile", "immobilité", "ennui", "lenteur", "heure", "temps",
        "nuit", "obscurité", "ombre", "calme", "tranquille", "paisible",
        "inerte", "figé", "suspendu", "veille", "guetter", "espérer",
        "longuement", "tard", "enfin", "patience", "monotonie", "habitude",
    ],
    "dialogue_echange": [
        "dit", "répondit", "demanda", "s'écria", "murmura", "reprit", "ajouta",
        "interrompit", "continua", "déclara", "avoua", "protesta", "s'exclama",
        "parole", "voix", "ton", "réplique", "silence", "question", "réponse",
        "conversation", "entretien", "échange", "propos", "discours", "parler",
        "dire", "lui dit", "lui répondit", "lui demanda", "lui murmura",
    ],
}


def _normalize(text: str) -> str:
    text = text.lower()
    text = re.sub(r"[^\w\s]", " ", text)
    return text


def infer_theme(text: str) -> str:
    """Infère le thème dominant d'un passage par comptage de mots-clés."""
    normalized = _normalize(text)
    words = normalized.split()
    word_set = set(words)

    scores: dict[str, int] = {}
    for theme, keywords in THEME_KEYWORDS.items():
        count = sum(1 for kw in keywords if kw in normalized)
        if count >= 2:
            scores[theme] = count

    if not scores:
        return "default"
    return max(scores, key=lambda t: scores[t])


# ---------------------------------------------------------------------------
# Connexion et initialisation
# ---------------------------------------------------------------------------

@contextmanager
def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA journal_mode = WAL")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db() -> None:
    """Crée les tables et index si inexistants."""
    is_new = not DB_PATH.exists()
    with get_conn() as conn:
        conn.executescript("""
        CREATE TABLE IF NOT EXISTS books (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            author      TEXT NOT NULL,
            title       TEXT NOT NULL,
            year        INTEGER,
            century     TEXT NOT NULL,
            source      TEXT NOT NULL,
            source_url  TEXT,
            UNIQUE(author, title)
        );

        CREATE TABLE IF NOT EXISTS canon_passages (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            book_id     INTEGER NOT NULL REFERENCES books(id) ON DELETE CASCADE,
            chapter     TEXT,
            mode        TEXT NOT NULL CHECK(mode IN ('phrase','paragraphe','extrait')),
            theme       TEXT NOT NULL,
            text        TEXT NOT NULL UNIQUE,
            word_count  INTEGER NOT NULL,
            created_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS ai_passages (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            canon_id    INTEGER NOT NULL REFERENCES canon_passages(id) ON DELETE CASCADE,
            author      TEXT NOT NULL,
            mode        TEXT NOT NULL,
            theme       TEXT NOT NULL,
            text        TEXT NOT NULL,
            used_count  INTEGER DEFAULT 0,
            created_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );

        CREATE INDEX IF NOT EXISTS idx_canon_mode_theme
            ON canon_passages(mode, theme);
        CREATE INDEX IF NOT EXISTS idx_canon_book
            ON canon_passages(book_id);
        CREATE INDEX IF NOT EXISTS idx_ai_canon
            ON ai_passages(canon_id);
        CREATE UNIQUE INDEX IF NOT EXISTS idx_ai_one_per_canon
            ON ai_passages(canon_id);
        """)
        if is_new:
            print(f"[db] Base initialisée : {DB_PATH.resolve()}")


# ---------------------------------------------------------------------------
# Insertions
# ---------------------------------------------------------------------------

def upsert_book(
    author: str,
    title: str,
    year: int | None,
    century: str,
    source: str,
    source_url: str | None = None,
) -> int:
    """Insère ou retrouve un livre, retourne son id."""
    with get_conn() as conn:
        conn.execute(
            """
            INSERT INTO books (author, title, year, century, source, source_url)
            VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT(author, title) DO UPDATE SET
                year       = excluded.year,
                century    = excluded.century,
                source     = excluded.source,
                source_url = excluded.source_url
            """,
            (author, title, year, century, source, source_url),
        )
        row = conn.execute(
            "SELECT id FROM books WHERE author = ? AND title = ?",
            (author, title),
        ).fetchone()
    return row["id"]


def insert_canon_passage(
    book_id: int,
    mode: str,
    text: str,
    theme: str | None = None,
    chapter: str | None = None,
) -> int | None:
    """
    Insère un passage canon.
    Retourne l'id inséré, ou None si le texte existe déjà (doublon ignoré).
    """
    resolved_theme = theme or infer_theme(text)
    word_count = len(text.split())
    with get_conn() as conn:
        try:
            cur = conn.execute(
                """
                INSERT INTO canon_passages (book_id, chapter, mode, theme, text, word_count)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (book_id, chapter, mode, resolved_theme, text, word_count),
            )
            return cur.lastrowid
        except sqlite3.IntegrityError:
            # UNIQUE(text) violation — doublon silencieux
            return None


def insert_ai_passage(
    canon_id: int,
    author: str,
    mode: str,
    theme: str,
    text: str,
) -> int:
    """Insère un passage IA et retourne son id."""
    with get_conn() as conn:
        cur = conn.execute(
            """
            INSERT INTO ai_passages (canon_id, author, mode, theme, text)
            VALUES (?, ?, ?, ?, ?)
            """,
            (canon_id, author, mode, theme, text),
        )
        return cur.lastrowid


def book_already_ingested(author: str, title: str) -> bool:
    """Retourne True si le livre existe déjà avec au moins un passage canon."""
    with get_conn() as conn:
        row = conn.execute(
            """
            SELECT 1
            FROM books b
            JOIN canon_passages cp ON cp.book_id = b.id
            WHERE b.author = ? AND b.title = ?
            LIMIT 1
            """,
            (author, title),
        ).fetchone()
    return row is not None


# ---------------------------------------------------------------------------
# Requêtes de jeu
# ---------------------------------------------------------------------------

def get_canon_needing_ai(
    target_per_canon: int = 1,
    mode: str | None = None,
    author: str | None = None,
    limit: int = 50,
) -> list[dict]:
    filters = ["(SELECT COUNT(*) FROM ai_passages a WHERE a.canon_id = cp.id) < ?"]
    params: list = [target_per_canon]

    if mode:
        filters.append("cp.mode = ?")
        params.append(mode)
    if author:
        filters.append("b.author LIKE ?")
        params.append(f"%{author}%")

    where = " AND ".join(filters)
    params.append(limit)  # on récupère plus pour shuffler

    query = f"""
        SELECT
            cp.id          AS canon_id,
            cp.mode,
            cp.theme,
            cp.text,
            cp.chapter,
            b.author,
            b.title        AS book_title,
            b.year,
            b.century,
            (SELECT COUNT(*) FROM ai_passages a WHERE a.canon_id = cp.id) AS ai_count
        FROM canon_passages cp
        JOIN books b ON b.id = cp.book_id
        WHERE {where}
        ORDER BY RANDOM()
        LIMIT ?
    """
    with get_conn() as conn:
        rows = conn.execute(query, params).fetchall()
    return [dict(r) for r in rows]


def get_game_round(
    mode: str | None = None,
    century: str | None = None,
) -> dict | None:
    filters = ["1=1"]
    params: list = []

    if mode:
        filters.append("cp.mode = ?")
        params.append(mode)
        if mode == "paragraphe":
            filters.append("cp.word_count >= 40")
    if century:
        filters.append("b.century = ?")
        params.append(century)

    where = " AND ".join(filters)

    query = f"""
        SELECT
            ai.id          AS ai_id,
            ai.text        AS ai_text,
            ai.used_count,
            cp.text        AS canon_text,
            cp.mode,
            cp.theme,
            cp.chapter,
            cp.word_count,
            b.author,
            b.title        AS book_title,
            b.year,
            b.century
        FROM ai_passages ai
        JOIN canon_passages cp ON cp.id = ai.canon_id
        JOIN books b ON b.id = cp.book_id
        WHERE {where}
        ORDER BY ai.used_count ASC
        LIMIT 1
    """
    with get_conn() as conn:
        row = conn.execute(query, params).fetchone()
        if row is None:
            return None
        ai_id = row["ai_id"]
        conn.execute(
            "UPDATE ai_passages SET used_count = used_count + 1 WHERE id = ?",
            (ai_id,),
        )
    return dict(row)


# ---------------------------------------------------------------------------
# Statistiques
# ---------------------------------------------------------------------------

def get_stats() -> None:
    """Affiche un résumé lisible de l'état de la base."""
    with get_conn() as conn:
        total_books = conn.execute("SELECT COUNT(*) FROM books").fetchone()[0]
        total_canon = conn.execute("SELECT COUNT(*) FROM canon_passages").fetchone()[0]
        total_ai    = conn.execute("SELECT COUNT(*) FROM ai_passages").fetchone()[0]

        print(f"\n{'='*55}")
        print(f"  APOCRYPHE — Statistiques base ({DB_PATH.name})")
        print(f"{'='*55}")
        print(f"  Livres     : {total_books}")
        print(f"  Passages canon : {total_canon}")
        print(f"  Pastiches IA   : {total_ai}")

        print(f"\n--- Passages canon par mode ---")
        rows = conn.execute(
            "SELECT mode, COUNT(*) AS n FROM canon_passages GROUP BY mode ORDER BY mode"
        ).fetchall()
        for r in rows:
            print(f"  {r['mode']:<12} : {r['n']}")

        print(f"\n--- Passages canon par auteur (top 10) ---")
        rows = conn.execute(
            """
            SELECT b.author, COUNT(cp.id) AS n
            FROM canon_passages cp JOIN books b ON b.id = cp.book_id
            GROUP BY b.author ORDER BY n DESC LIMIT 10
            """
        ).fetchall()
        for r in rows:
            print(f"  {r['author']:<35} : {r['n']}")

        print(f"\n--- Pastiches IA par auteur ---")
        rows = conn.execute(
            """
            SELECT ai.author, COUNT(*) AS n
            FROM ai_passages ai GROUP BY ai.author ORDER BY n DESC
            """
        ).fetchall()
        for r in rows:
            print(f"  {r['author']:<35} : {r['n']}")

        print(f"\n--- Passages canon sans pastiche IA ---")
        missing = conn.execute(
            """
            SELECT COUNT(*) FROM canon_passages cp
            WHERE (SELECT COUNT(*) FROM ai_passages a WHERE a.canon_id = cp.id) = 0
            """
        ).fetchone()[0]
        print(f"  {missing} passages sans pastiche IA")
        print(f"{'='*55}\n")


# ---------------------------------------------------------------------------
# Entrée directe (diagnostic rapide)
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    init_db()
    get_stats()