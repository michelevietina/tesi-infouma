#!/usr/bin/env python3
"""
merger.py v2 — Unisce i file data_NNN.js in un unico merged_all.js
Compatibile con la struttura ad albero dei commenti (replies annidate).

Uso:
    python merger.py                            # tutto → merged_all.js
    python merger.py --out bodybuilding.js      # nome custom
    python merger.py --files data_001.js data_002.js  # file specifici
    python merger.py --stats                    # solo statistiche, no file
"""

import argparse
import json
import re
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

from config import OUTPUT_DIR


def load_js(path: Path) -> dict | None:
    text = path.read_text(encoding="utf-8")
    match = re.search(r"const\s+BB_DATA\s*=\s*(\{.*\})\s*;?\s*$", text, re.DOTALL)
    if not match:
        print(f"  [WARN] Formato non riconosciuto: {path.name}")
        return None
    try:
        return json.loads(match.group(1))
    except json.JSONDecodeError as e:
        print(f"  [ERRORE] JSON non valido in {path.name}: {e}")
        return None


def count_comments_recursive(comments: list) -> int:
    total = 0
    for c in comments:
        total += 1 + count_comments_recursive(c.get("replies", []))
    return total


def print_stats(posts: list[dict]) -> None:
    """Stampa statistiche dettagliate sul dataset."""
    total_comments = sum(count_comments_recursive(p.get("comments", [])) for p in posts)
    by_theme = defaultdict(int)
    by_sub = defaultdict(int)
    for p in posts:
        by_theme[p.get("theme", "unknown")] += 1
        by_sub[p.get("subreddit", "unknown")] += 1

    print(f"\n{'─'*50}")
    print(f"  Post totali:     {len(posts)}")
    print(f"  Commenti totali: {total_comments}")
    print(f"\n  Per tema:")
    for theme, n in sorted(by_theme.items(), key=lambda x: -x[1]):
        print(f"    {theme:<20} {n:>5} post")
    print(f"\n  Per subreddit:")
    for sub, n in sorted(by_sub.items(), key=lambda x: -x[1]):
        print(f"    r/{sub:<20} {n:>5} post")
    print(f"{'─'*50}\n")


def merge(input_files: list[Path], output_path: Path) -> None:
    all_posts: dict[str, dict] = {}
    sources = []

    for f in input_files:
        print(f"  Carico: {f.name}")
        data = load_js(f)
        if not data:
            continue

        posts = data.get("posts", [])
        meta = data.get("meta", {})
        new = 0

        for post in posts:
            pid = post.get("id")
            if pid and pid not in all_posts:
                all_posts[pid] = post
                new += 1

        sources.append({
            "file":         f.name,
            "scraped_at":   meta.get("scraped_at"),
            "posts_in_file": len(posts),
            "new_added":    new,
        })
        print(f"    → {new} nuovi / {len(posts) - new} duplicati scartati")

    # Ordina per score decrescente
    sorted_posts = sorted(
        all_posts.values(),
        key=lambda p: p.get("score", 0),
        reverse=True,
    )

    total_comments = sum(
        count_comments_recursive(p.get("comments", []))
        for p in sorted_posts
    )

    merged_meta = {
        "merged_at":      datetime.now(timezone.utc).isoformat(),
        "total_posts":    len(sorted_posts),
        "total_comments": total_comments,
        "source_files":   sources,
    }

    js = f"const BB_DATA = {json.dumps({'meta': merged_meta, 'posts': sorted_posts}, ensure_ascii=False, indent=2)};\n"
    output_path.write_text(js, encoding="utf-8")

    print(f"\n✓ {output_path}")
    print_stats(sorted_posts)
    print(f"  Dimensione: {output_path.stat().st_size / 1024:.1f} KB")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", default="merged_all.js")
    parser.add_argument("--files", nargs="*")
    parser.add_argument("--stats", action="store_true",
                        help="Mostra solo statistiche senza generare file")
    args = parser.parse_args()

    output_dir = Path(OUTPUT_DIR)
    input_files = (
        [output_dir / f for f in args.files]
        if args.files
        else sorted(output_dir.glob("data_*.js"))
    )

    if not input_files:
        print(f"Nessun file trovato in '{output_dir}/'. Esegui prima scraper.py.")
        return

    print(f"\n=== Merger — {len(input_files)} file ===\n")

    if args.stats:
        # Solo statistiche sull'ultimo file o sul merged esistente
        target = output_dir / args.out
        if target.exists():
            data = load_js(target)
            if data:
                print_stats(data.get("posts", []))
        else:
            print(f"File {target} non trovato. Esegui prima il merge.")
        return

    merge(input_files, output_dir / args.out)

    print("""
Come usare in JavaScript:
  <script src="output_js/merged_all.js"></script>
  <script>
    // Tutti i post
    const posts = BB_DATA.posts;

    // Filtra per tema
    const oldSchool    = posts.filter(p => p.theme === "old_school");
    const scienceBased = posts.filter(p => p.theme === "science_based");

    // Conta commenti totali (funzione ricorsiva)
    function countComments(comments) {
      return comments.reduce((n, c) => n + 1 + countComments(c.replies || []), 0);
    }

    // Post più discussi
    const topDiscussed = [...posts]
      .sort((a, b) => countComments(b.comments) - countComments(a.comments))
      .slice(0, 10);
  </script>
""")


if __name__ == "__main__":
    main()