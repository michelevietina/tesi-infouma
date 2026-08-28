#!/usr/bin/env python3

import json
import re
import time
import urllib.request
import urllib.parse
from datetime import datetime, timezone
from pathlib import Path

try:
    from langdetect import detect, LangDetectException
    LANGDETECT_AVAILABLE = True
except ImportError:
    LANGDETECT_AVAILABLE = False
    print("[WARN] langdetect non installato — pip install langdetect")

from config import (
    ITALIAN_SUBS, MIN_SCORE_IT, MAX_COMMENT_DEPTH,
    MIN_COMMENT_CHARS, REQUEST_DELAY, OUTPUT_DIR,
    USER_AGENT, BB_KEYWORDS,
)



def reddit_get(url: str):
    headers = {"User-Agent": USER_AGENT, "Accept": "application/json"}
    try:
        req = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(req, timeout=15) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        print(f"  [HTTP {e.code}] {url[-70:]}")
        return None
    except Exception as exc:
        print(f"  [ERRORE] {exc}")
        return None


_IT_MARKERS = [
    r"\bè\b", r"\bperò\b", r"\bquindi\b", r"\bcomunque\b",
    r"\bnon\b", r"\bsono\b", r"\babbiamo\b", r"\bperché\b",
    r"\ballenamento\b", r"\bpalestra\b", r"\bscheda\b",
    r"\bmassa\b", r"\bipertrofia\b", r"\bdella\b", r"\banche\b",
]

def is_italian(text: str) -> bool:
    """
    Restituisce True se il testo è probabilmente italiano.
    - Testi molto corti (< 15 caratteri) passano sempre: troppo brevi per decidere.
    - Se langdetect è installato, lo usa come giudice principale.
    - Altrimenti usa i marcatori morfologici italiani come fallback.
    """
    if not text or len(text.strip()) < 15:
        return True

    if LANGDETECT_AVAILABLE:
        try:
            return detect(text) == "it"
        except LangDetectException:
            pass

    # Fallback: almeno un marcatore italiano esclusivo
    return any(re.search(p, text, re.IGNORECASE) for p in _IT_MARKERS)


def is_bodybuilding(text: str) -> bool:
    """Restituisce True se il testo contiene almeno una keyword di settore."""
    t = text.lower()
    return any(k in t for k in BB_KEYWORDS)

# ---------------------------------------------------------------------------
# UTILS
# ---------------------------------------------------------------------------

def clean(text: str) -> str:
    if not text:
        return ""
    text = re.sub(r"[\u200b\u200c\u200d\ufeff]", "", text)
    return text.strip()

def build_post(p: dict, subreddit: str) -> dict:
    return {
        "id":           p.get("id", ""),
        "subreddit":    p.get("subreddit", subreddit),
        "title":        clean(p.get("title", "")),
        "selftext":     clean(p.get("selftext", "")),
        "author":       p.get("author", "[deleted]"),
        "score":        p.get("score", 0),
        "upvote_ratio": p.get("upvote_ratio", 0),
        "num_comments": p.get("num_comments", 0),
        "url":          "https://www.reddit.com" + p.get("permalink", ""),
        "created_utc":  p.get("created_utc"),
        "flair":        p.get("link_flair_text") or "",
        "comments":     [],
    }

# ---------------------------------------------------------------------------
# FETCH POST con paginazione
# ---------------------------------------------------------------------------

def fetch_posts(subreddit: str, target: int = 300) -> list[dict]:
    """
    Scarica i post hot di un subreddit con paginazione completa.
    - limit=100 per pagina (massimo Reddit)
    - scorre con token `after` finché non esaurisce il contenuto
    - applica filtri: lingua italiana + pertinenza bodybuilding
    """
    posts = []
    after = None
    page = 1
    base = f"https://www.reddit.com/r/{subreddit}/hot.json"

    print(f"\n[r/{subreddit}]")

    while len(posts) < target:
        params = {"limit": 100, "raw_json": 1}
        if after:
            params["after"] = after

        url = base + "?" + urllib.parse.urlencode(params)
        print(f"  pagina {page} ({len(posts)} post finora)…")

        data = reddit_get(url)
        time.sleep(REQUEST_DELAY)

        if not data or "data" not in data:
            break

        children = data["data"].get("children", [])
        if not children:
            print("  → nessun altro contenuto")
            break

        nuovi = 0
        scartati_score = 0
        scartati_lingua = 0
        scartati_tema = 0

        for child in children:
            p = child.get("data", {})

            if p.get("score", 0) < MIN_SCORE_IT:
                scartati_score += 1
                continue
            if p.get("over_18", False):
                continue

            title = clean(p.get("title", ""))
            body  = clean(p.get("selftext", ""))
            full  = f"{title} {body}"

            if not is_italian(full):
                scartati_lingua += 1
                continue

            if not is_bodybuilding(full):
                scartati_tema += 1
                continue

            posts.append(build_post(p, subreddit))
            nuovi += 1

        print(
            f"  → {nuovi} aggiunti | "
            f"scartati: {scartati_score} score, "
            f"{scartati_lingua} lingua, "
            f"{scartati_tema} tema"
        )

        after = data["data"].get("after")
        if not after:
            print("  → fine contenuto")
            break

        page += 1

    print(f"  TOTALE r/{subreddit}: {len(posts)} post validi")
    return posts

# ---------------------------------------------------------------------------
# COMMENTI AD ALBERO
# ---------------------------------------------------------------------------

def parse_comment_tree(children: list, depth: int = 0) -> list[dict]:
    """
    Costruisce ricorsivamente l'albero dei commenti.
    Ogni commento ha un campo `replies` con i figli annidati.
    Filtra: lingua italiana, lunghezza minima, commenti eliminati.
    """
    if depth > MAX_COMMENT_DEPTH:
        return []

    result = []
    for child in children:
        if child.get("kind") == "more":
            continue  # commenti collassati — non recuperabili senza API
        if child.get("kind") != "t1":
            continue

        c = child.get("data", {})
        body = clean(c.get("body", ""))

        # Filtri base
        if not body or body in ("[deleted]", "[removed]"):
            continue
        if len(body) < MIN_COMMENT_CHARS:
            continue

        # Filtro lingua sui commenti
        if not is_italian(body):
            continue

        
        nested = []
        replies_data = c.get("replies")
        if isinstance(replies_data, dict):
            nested = parse_comment_tree(
                replies_data.get("data", {}).get("children", []),
                depth + 1,
            )

        result.append({
            "id":          c.get("id", ""),
            "author":      c.get("author", "[deleted]"),
            "body":        body,
            "score":       c.get("score", 0),
            "created_utc": c.get("created_utc"),
            "depth":       depth,
            "replies":     nested,
        })

    return result


def fetch_comment_tree(post: dict) -> list[dict]:
    """Scarica e costruisce l'albero completo dei commenti di un post."""
    url = post["url"].rstrip("/") + ".json?limit=500&raw_json=1"
    data = reddit_get(url)
    time.sleep(REQUEST_DELAY)

    if not data or not isinstance(data, list) or len(data) < 2:
        return []

    top_children = data[1].get("data", {}).get("children", [])
    return parse_comment_tree(top_children, depth=0)


def count_comments(tree: list) -> int:
    return sum(1 + count_comments(c.get("replies", [])) for c in tree)

# ---------------------------------------------------------------------------
# OUTPUT JS numerato
# ---------------------------------------------------------------------------

def get_next_filename(output_dir: Path) -> Path:
    existing = sorted(output_dir.glob("data_*.js"))
    index = int(existing[-1].stem.split("_")[1]) + 1 if existing else 1
    return output_dir / f"data_{index:03d}.js"

# ---------------------------------------------------------------------------
# MAIN
# ---------------------------------------------------------------------------

def main():
    output_dir = Path(OUTPUT_DIR)
    output_dir.mkdir(exist_ok=True)

    run_ts = datetime.now(timezone.utc).isoformat()
    print(f"\n{'='*60}")
    print(f"Scraping avviato: {run_ts}")
    print(f"Subreddit: {', '.join(ITALIAN_SUBS)}")
    print(f"{'='*60}")

    all_posts: dict[str, dict] = {}

    # 1. Raccoglie post da tutti i subreddit italiani
    for sub in ITALIAN_SUBS:
        for post in fetch_posts(sub, target=300):
            all_posts.setdefault(post["id"], post)

    unique = list(all_posts.values())
    print(f"\n── POST UNICI: {len(unique)} ──────────────────────────────")

    # 2. Fetch commenti per ogni post
    print("\n── FETCH COMMENTI ──────────────────────────────────────────")
    total_comments = 0
    for i, post in enumerate(unique, 1):
        print(f"  [{i:3d}/{len(unique)}] {post['title'][:52]}…")
        tree = fetch_comment_tree(post)
        post["comments"] = tree
        n = count_comments(tree)
        total_comments += n
        print(f"         {n} commenti italiani")

    # 3. Salva JS numerato
    unique.sort(key=lambda p: p.get("score", 0), reverse=True)

    meta = {
        "scraped_at":      run_ts,
        "subreddits":      ITALIAN_SUBS,
        "total_posts":     len(unique),
        "total_comments":  total_comments,
        "langdetect_used": LANGDETECT_AVAILABLE,
    }
    js = f"const BB_DATA = {json.dumps({'meta': meta, 'posts': unique}, ensure_ascii=False, indent=2)};\n"

    out_file = get_next_filename(output_dir)
    out_file.write_text(js, encoding="utf-8")

    print(f"\n{'='*60}")
    print(f"✓  {out_file}")
    print(f"   Post:     {len(unique)}")
    print(f"   Commenti: {total_comments}")
    print(f"   Dim:      {out_file.stat().st_size / 1024:.1f} KB")
    print(f"{'='*60}\n")


if __name__ == "__main__":
    main()