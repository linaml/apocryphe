"""
ingest_wikisource.py — Ingestion de Wikisource FR dans canon_or_ai.db.

Usage :
    python ingest_wikisource.py                    # ingestion complète
    python ingest_wikisource.py --dry-run          # aucune écriture BDD
    python ingest_wikisource.py --limit-books 3    # 3 premiers livres du catalogue
    python ingest_wikisource.py --author Flaubert  # livres d'un auteur précis
"""

from __future__ import annotations

import argparse
import re
import time
from dataclasses import dataclass, field
from typing import Generator

import requests
from bs4 import BeautifulSoup, Tag

import database as db

# ---------------------------------------------------------------------------
# Configuration HTTP
# ---------------------------------------------------------------------------

BASE_API = "https://fr.wikisource.org/w/api.php"
BASE_URL = "https://fr.wikisource.org/wiki/"
HEADERS  = {
    "User-Agent": (
        "ApocrypheBot/1.0 (jeu stylométrique éducatif; "
        "contact: apocryphe-bot@example.com)"
    )
}
POLITE_DELAY = 1.2   # secondes entre requêtes API

_DIALOGUE_RE = re.compile(r"^\s*[—–-]\s*")
_QUOTE_OPEN_RE = re.compile(r"^\s*«")

# ---------------------------------------------------------------------------
# Catalogue des œuvres
# ---------------------------------------------------------------------------

@dataclass
class BookEntry:
    author:     str
    title:      str
    year:       int | None
    century:    str
    pages:      list[str]          # titres Wikisource (sans le préfixe /wiki/)
    source_url: str = ""


def _ws_url(title: str) -> str:
    return BASE_URL + title


# Construction du catalogue
BOOKS_CATALOG: list[BookEntry] = [
    # --- XVIe ---
    BookEntry(
        author="François Rabelais",
        title="Gargantua",
        year=1534,
        century="XVIe",
        pages=["Gargantua_et_Pantagruel_(Texte_transcrit_et_annoté_par_Clouzot)/Gargantua"],
    ),
    # --- XVIIe ---
    BookEntry(
        author="Madame de La Fayette",
        title="La Princesse de Clèves",
        year=1678,
        century="XVIIe",
        pages=[
            "La_Princesse_de_Clèves,_édition_Lepetit,_1820/Première_partie",
            "La_Princesse_de_Clèves,_édition_Lepetit,_1820/Seconde_partie",
            "La_Princesse_de_Clèves,_édition_Lepetit,_1820/Troisième_partie",
            "La_Princesse_de_Clèves,_édition_Lepetit,_1820/Quatrième_partie",
        ],
    ),
    # --- XVIIIe ---
    BookEntry(
        author="Voltaire",
        title="Candide, ou l'Optimisme",
        year=1759,
        century="XVIIIe",
        pages=[
            f"Candide,_ou_l’Optimisme/Garnier_1877/Chapitre_{i}"
            for i in range(1, 31)
        ],
    ),
    BookEntry(
        author="Choderlos de Laclos",
        title="Les Liaisons dangereuses",
        year=1782,
        century="XVIIIe",
        pages=[
            f"Les_Liaisons_dangereuses/Lettre_{i}"
            for i in range(1, 176)
        ],
    ),
    BookEntry(
        author="Jean-Jacques Rousseau",
        title="Les Rêveries du promeneur solitaire",
        year=1782,
        century="XVIIIe",
        pages=["Les_Rêveries_du_promeneur_solitaire/Texte_entier"],
    ),
    # --- XIXe ---
    BookEntry(
        author="Stendhal",
        title="Le Rouge et le Noir",
        year=1830,
        century="XIXe",
        pages=[],  # découverte dynamique depuis la page principale
        source_url=_ws_url("Le_Rouge_et_le_Noir"),
    ),
    BookEntry(
        author="Stendhal",
        title="La Chartreuse de Parme",
        year=1839,
        century="XIXe",
        pages=[
            f"La_Chartreuse_de_Parme_(édition_Martineau,_1927)/Chapitre_{n}"
                for n in [
                    "I","II","III","IV","V","VI","VII","VIII","IX","X", "XI","XII","XIII","XIV","XV","XVI","XVII","XVIII", "XIX","XX","XXI","XXII","XXIII","XXIV","XXV","XXVI","XXVII", "XXVIII"
                ]
        ],
    ),
    BookEntry(
        author="Honoré de Balzac",
        title="Le Père Goriot",
        year=1835,
        century="XIXe",
        pages=["Le_Père_Goriot_(1855)"],
    ),
    BookEntry(
        author="Honoré de Balzac",
        title="Illusions perdues",
        year=1843,
        century="XIXe",
        pages=[
            "Illusions_perdues/Les_Deux_Poètes",
            "Illusions_perdues/Un_grand_homme_de_province_à_Paris",
            "Illusions_perdues/Ève_et_David",
        ],
    ),
    BookEntry(
        author="Victor Hugo",
        title="Le Dernier Jour d'un condamné",
        year=1829,
        century="XIXe",
        pages=[
            f"Le_Dernier_Jour_d’un_Condamné/{i:02d}"
            for i in range(1, 50)
        ],
    ),
    BookEntry(
        author="Victor Hugo",
        title="Les Misérables",
        year=1862,
        century="XIXe",
        pages=[],  # découverte dynamique
        source_url=_ws_url("Les_Misérables"),
    ),
    BookEntry(
        author="Alexandre Dumas",
        title="Le Comte de Monte-Cristo",
        year=1846,
        century="XIXe",
        pages=["Le_Comte_de_Monte-Cristo/Texte_entier"],
    ),
    BookEntry(
        author="George Sand",
        title="La Mare au diable",
        year=1846,
        century="XIXe",
        pages=["La_Mare_au_diable/Texte_entier"],
    ),
    BookEntry(
        author="Gustave Flaubert",
        title="Madame Bovary",
        year=1857,
        century="XIXe",
        pages=["Madame_Bovary/Texte_entier"],
    ),
    BookEntry(
        author="Gustave Flaubert",
        title="L’Éducation sentimentale",
        year=1869,
        century="XIXe",
        pages=[
            f"L’Éducation_sentimentale_(1845)/{n}"
            for n in [
                "I","II","III","IV","V","VI","VII","VIII","IX","X",
                "XI","XII","XIII","XIV","XV","XVI","XVII","XVIII",
                "XIX","XX","XXI","XXII","XXIII","XXIV","XXV","XXVI","XXVII",
            ]
        ],
    ),
    BookEntry(
        author="Émile Zola",
        title="Germinal",
        year=1885,
        century="XIXe",
        pages=["Germinal/Texte_entier"],
    ),
    BookEntry(
        author="Émile Zola",
        title="Au Bonheur des Dames",
        year=1883,
        century="XIXe",
        pages=["Au_bonheur_des_dames/Texte_entier"],
    ),
    BookEntry(
        author="Guy de Maupassant",
        title="Bel-Ami",
        year=1885,
        century="XIXe",
        pages=[
            f"Bel-Ami/Édition_Conard,_1910/Bel-Ami/Première_partie/{ch}"
            for ch in ["I","II","III","IV","V","VI","VII","VIII"]
        ] + [
            f"Bel-Ami/Édition_Conard,_1910/Bel-Ami/Deuxième_partie/{ch}"
            for ch in ["I","II","III","IV","V","VI","VII","VIII","IX","X"]
        ],
    ),
    # --- XXe ---
    BookEntry(
        author="Marcel Proust",
        title="Du côté de chez Swann",
        year=1913,
        century="XXe",
        pages=["Du_côté_de_chez_Swann/Texte_entier"],
    ),
    BookEntry(
        author="Alain-Fournier",
        title="Le Grand Meaulnes",
        year=1913,
        century="XXe",
        pages=["Le_Grand_Meaulnes/Texte_entier"],
    ),
    BookEntry(
        author="Colette",
        title="Claudine à l'école",
        year=1900,
        century="XXe",
        pages=["Claudine_à_l’École/Texte_entier"],
    ),
]

# ---------------------------------------------------------------------------
# Couche HTTP / Wikisource
# ---------------------------------------------------------------------------

def _api_get(params: dict) -> dict:
    """Appel API MediaWiki avec délai poli."""
    params.setdefault("format", "json")
    params.setdefault("formatversion", "2")
    resp = requests.get(BASE_API, params=params, headers=HEADERS, timeout=20)
    resp.raise_for_status()
    time.sleep(POLITE_DELAY)
    return resp.json()


def page_exists(title: str) -> bool:
    """Vérifie si une page Wikisource existe (pas un redlink)."""
    data = _api_get({"action": "query", "titles": title, "prop": "info"})
    pages = data.get("query", {}).get("pages", [])
    if not pages:
        return False
    page = pages[0] if isinstance(pages, list) else list(pages.values())[0]
    return page.get("missing") is not True and page.get("invalid") is not True


def fetch_page_html(title: str) -> str | None:
    """Récupère le HTML parsé d'une page Wikisource. Retourne None si absente."""
    data = _api_get({
        "action": "parse",
        "page":   title,
        "prop":   "text",
    })
    if "error" in data:
        return None
    text=data.get("parse",{}).get("text")
    if isinstance(text,dict):
        return text.get("*")
    return text if isinstance(text,str) else None



def discover_subpages(root_title: str, pattern: str) -> list[str]:
    """
    Découvre les sous-pages d'un titre via l'API allpages.
    `pattern` est une chaîne que le titre doit contenir.
    """
    found = []
    apcontinue = None
    prefix = root_title + "/"
    while True:
        params = {
            "action":    "query",
            "list":      "allpages",
            "apprefix":  prefix.replace(" ", "_"),
            "apnamespace": 0,
            "aplimit":   "max",
        }
        if apcontinue:
            params["apcontinue"] = apcontinue
        data = _api_get(params)
        pages = data.get("query", {}).get("allpages", [])
        for p in pages:
            t = p["title"].replace(" ", "_")
            if pattern in t:
                found.append(t)
        cont = data.get("continue", {})
        if "apcontinue" not in cont:
            break
        apcontinue = cont["apcontinue"]
    return sorted(found)


# Découverte dynamique pour Le Rouge et le Noir
def discover_rouge_noir() -> list[str]:
    return discover_subpages("Le_Rouge_et_le_Noir", "Chapitre")


# Découverte dynamique pour Les Misérables
def discover_miserables() -> list[str]:
    """
    Cherche les pages de la forme Les_Misérables/Tome_X/Livre_Y/ZZ
    pour les tomes 1 à 5 en laissant l'API allpages trouver les chapitres.
    """
    pages = []
    for tome in range(1, 6):
        prefix = f"Les_Misérables/Tome_{tome}"
        sub = discover_subpages(prefix, "/")
        # Garder seulement les feuilles (chapitres numerotés)
        pages.extend([p for p in sub if re.search(r"/\d{2}$", p)])
    return sorted(pages)


# ---------------------------------------------------------------------------
# Nettoyage HTML → paragraphes propres
# ---------------------------------------------------------------------------

_LETTRE_RE  = re.compile(r"^\s*Lettre\s+\w+", re.IGNORECASE)
_HEADER_RE  = re.compile(r"^(chapitre|partie|livre|tome|lettre|note|préface|avant-propos)\b", re.IGNORECASE)
_SENTENCE_END = re.compile(r"(?<=[.!?»])\s+(?=[A-ZÀ-Ü«\"])")


def _clean_soup(html: str) -> BeautifulSoup:
    soup = BeautifulSoup(html, "html.parser")
    for tag in soup.select(
        "sup.reference, .mw-editsection, table, figure, .ws-noexport, "
        ".bandeau-portail, .navigation-not-searchable, .NavFrame, "
        ".noprint, .mw-empty-elt, .toc, .sister-project, "
        "script, style"
    ):
        tag.decompose()
    return soup


def extract_paragraphs(html: str, chapter_label: str = "") -> list[tuple[str, bool]]:
    """
    Retourne (texte, is_dialogue).
    is_dialogue = True si le paragraphe commence par — ou «.
    """
    soup = _clean_soup(html)
    result = []
    for p in soup.find_all("p"):
        text = p.get_text(" ", strip=True)
        text = re.sub(r"\s+", " ", text).strip()
        if not text:
            continue
        if len(text.split()) < 25:
            continue
        if _LETTRE_RE.match(text):
            continue
        if _HEADER_RE.match(text):
            continue
        is_dialogue = bool(_DIALOGUE_RE.match(text) or _QUOTE_OPEN_RE.match(text))
        result.append((text, is_dialogue))
    return result


# ---------------------------------------------------------------------------
# Découpage en passages
# ---------------------------------------------------------------------------

MIN_PHRASE_W  = 12
MAX_PHRASE_W  = 80
MIN_PARA_W    = 12
MAX_PARA_W    = 185
MIN_EXTRAIT_W = 170
MAX_EXTRAIT_W = 380


def _split_sentences(text: str) -> list[str]:
    parts = re.split(r"(?<=[.!?])\s+(?=[A-ZÀ-Ü—])", text)
    sentences = []
    for s in parts:
        s = s.strip()
        if not s:
            continue
        # Guillemets déséquilibrés
        if s.count("«") != s.count("»"):
            continue
        # Phrase sans conclusion : se termine par : , ; ou — 
        if re.search(r"[:,;—]\s*$", s):
            continue
        sentences.append(s)
    return sentences


def yield_passages(
    paragraphs: list[tuple[str, bool]],
    chapter: str = "",
) -> Generator[tuple[str, str, str], None, None]:
    for text, is_dial in paragraphs:
        wc = len(text.split())
        theme = db.infer_theme(text)

        if is_dial:
            # dialogue long → paragraphe uniquement
            if MIN_PARA_W <= wc <= MAX_PARA_W:
                yield ("paragraphe", theme, text)
            # dans tous les cas, phrases narratives entre les tirets
            for sent in _split_sentences(text):
                sw = len(sent.split())
                if MIN_PHRASE_W <= sw <= MAX_PHRASE_W:
                    yield ("phrase", theme, sent)
        else:
            # narratif : paragraphe + phrases
            if MIN_PARA_W <= wc <= MAX_PARA_W:
                yield ("paragraphe", theme, text)
            for sent in _split_sentences(text):
                sw = len(sent.split())
                if MIN_PHRASE_W <= sw <= MAX_PHRASE_W:
                    yield ("phrase", theme, sent)

    # extraits : narratif uniquement, pas de dialogue
    narrative_texts = [text for text, is_dial in paragraphs if not is_dial]
    for i in range(len(narrative_texts)):
        for j in range(i + 2, min(i + 4, len(narrative_texts) + 1)):
            combined = " ".join(narrative_texts[i:j])
            wc = len(combined.split())
            if MIN_EXTRAIT_W <= wc <= MAX_EXTRAIT_W:
                theme = db.infer_theme(combined)
                yield ("extrait", theme, combined)


# ---------------------------------------------------------------------------
# Ingestion d'un livre
# ---------------------------------------------------------------------------

def _resolve_pages(entry: BookEntry) -> list[str]:
    """
    Retourne la liste effective de pages à ingérer.
    Pour les livres à découverte dynamique (pages=[]), lance la découverte.
    """
    if entry.pages:
        return entry.pages

    # Découverte dynamique
    if "Rouge_et_le_Noir" in (entry.source_url or ""):
        print(f"  [discover] Rouge et le Noir…")
        return discover_rouge_noir()
    if "Misérables" in (entry.source_url or ""):
        print(f"  [discover] Les Misérables (tomes 1-5)…")
        return discover_miserables()

    return []


def ingest_book(entry: BookEntry, dry_run: bool = False) -> dict[str, int]:
    """
    Ingère un livre complet.
    Retourne un dict de compteurs : pages_ok, pages_skip, phrase, paragraphe, extrait.
    """
    counters = {
        "pages_ok": 0, "pages_skip": 0,
        "phrase": 0, "paragraphe": 0, "extrait": 0,
    }

    if not dry_run and db.book_already_ingested(entry.author, entry.title):
        print("  [skip] Livre déjà ingéré en base.")
        return counters

    book_id: int | None = None
    if not dry_run:
        db.init_db()
        book_id = db.upsert_book(
            author=entry.author,
            title=entry.title,
            year=entry.year,
            century=entry.century,
            source="wikisource",
            source_url=entry.source_url or _ws_url(entry.pages[0] if entry.pages else ""),
        )

    pages = _resolve_pages(entry)
    print(f"  Pages à traiter : {len(pages)}")

    for page_title in pages:
        chapter_label = page_title.rsplit("/", 1)[-1]

        html = fetch_page_html(page_title)
        if html is None:
            print(f"    [skip] {page_title} — page absente")
            counters["pages_skip"] += 1
            continue

        paragraphs = extract_paragraphs(html, chapter_label)
        if not paragraphs:
            print(f"    [skip] {page_title} — aucun paragraphe valide")
            counters["pages_skip"] += 1
            continue

        counters["pages_ok"] += 1

        for mode, theme, text in yield_passages(paragraphs, chapter_label):
            counters[mode] += 1
            if not dry_run and book_id is not None:
                db.insert_canon_passage(
                    book_id=book_id,
                    mode=mode,
                    text=text,
                    theme=theme,
                    chapter=chapter_label,
                )

    return counters


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(
        description="Ingère les œuvres de Wikisource FR dans canon_or_ai.db"
    )
    p.add_argument(
        "--limit-books", type=int, default=None, metavar="N",
        help="Limite le nombre de livres traités (test rapide)",
    )
    p.add_argument(
        "--author", type=str, default=None, metavar="NOM",
        help="Filtre sur un auteur (correspondance partielle, insensible à la casse)",
    )
    p.add_argument(
        "--dry-run", action="store_true",
        help="Simule l'ingestion sans écrire en base",
    )
    return p.parse_args()


def main() -> None:
    args = parse_args()

    catalog = BOOKS_CATALOG
    if args.author:
        needle = args.author.lower()
        catalog = [b for b in catalog if needle in b.author.lower()]
        print(f"[filter] Auteur contenant « {args.author} » : {len(catalog)} livre(s)")
    if args.limit_books is not None:
        catalog = catalog[: args.limit_books]
        print(f"[filter] Limité à {args.limit_books} livre(s)")

    if args.dry_run:
        print("[dry-run] Aucune écriture en base.")

    if not args.dry_run:
        db.init_db()

    total: dict[str, int] = {
        "pages_ok": 0, "pages_skip": 0,
        "phrase": 0, "paragraphe": 0, "extrait": 0,
    }

    for i, entry in enumerate(catalog, 1):
        print(f"\n[{i}/{len(catalog)}] {entry.author} — {entry.title} ({entry.century})")
        counts = ingest_book(entry, dry_run=args.dry_run)
        for k, v in counts.items():
            total[k] += v
        print(
            f"  → pages ok={counts['pages_ok']} skip={counts['pages_skip']} "
            f"| phrase={counts['phrase']} para={counts['paragraphe']} "
            f"extrait={counts['extrait']}"
        )

    print("\n" + "=" * 55)
    print("  TOTAL INGESTION")
    print(f"  Pages traitées : {total['pages_ok']}  ignorées : {total['pages_skip']}")
    print(
        f"  Passages — phrase={total['phrase']}  "
        f"paragraphe={total['paragraphe']}  extrait={total['extrait']}"
    )
    print("=" * 55)

    if not args.dry_run:
        db.get_stats()


if __name__ == "__main__":
    main()