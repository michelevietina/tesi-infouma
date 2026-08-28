

import json
import os
import time
from datetime import datetime
import requests


API_KEY = "AIzaSyD0VACQHt7G72889x4kmXER6XP00jJnLYg"

BASE_DIR               = "dataset_youtube"
REQUEST_DELAY          = 0.5   
MAX_COMMENTS_PER_VIDEO = 200  
MIN_COMMENT_CHARS      = 0  

# Range di date — formato RFC 3339 richiesto dall'API YouTube
DATE_FROM = "2020-01-01T00:00:00Z"   # ← dal 1 gennaio 2020
DATE_TO   = datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")  # ← oggi



creators = [
    {"name": "GianzCoach",             "channel_id": "UCSswlFwBc9JSPD8fOUfK9Nw"},
    {"name": "Dennis_Calla",           "channel_id": "UCtu6kDOYxgAJ-kc5beikkwA"},
    {"name": "Danny_Lazzarin",         "channel_id": "UCXtbqX7hvV0bnGgnUfhcHSA"},
    {"name": "Umberto_Miletto",        "channel_id": "UCW0ey5r2FccUFpov3nMEVMg"},
    {"name": "Domingo_Poliandri",      "channel_id": "UCzmymW-qUwBXrtVoJUboDog"},
    {"name": "Marco_Tomasin",          "channel_id": "UCay6iZuhXxp2EKYGalLo1bA"},
    {"name": "Sergio_Chisari",         "channel_id": "UC8g94Oh8XK1NnuLm1k3vGCw"},
    {"name": "Andrea_Presti",          "channel_id": "UC58d7cLvXt9ZZq7sG7O-KRA"},
    {"name": "Danny_Enrico",           "channel_id": "UCTPj4leEbe7nCyiKT48TJMQ"},
    {"name": "Mattia_Cadinu",          "channel_id": "UCSrEIkz0bCCTC3x6TJC1VrQ"},
    {"name": "Flavio_Raponi",          "channel_id": "UCKs9rogGuP8J_KqmK5N-otQ"},
    {"name": "Coach_Cristiano_Fallai", "channel_id": "UCPQq1Pvl61Z3uj_dFP1lpAw"},
    {"name": "Aldo_Masolo",            "channel_id": "UCvb1MbLoCmwZIBZPyiJYmCA"},
    {"name": "Danila_Cattani",         "channel_id": "UCO-2NTPBh1zqmA1x8hPX_3Q"},
    {"name": "William_Sghinolfi",      "channel_id": "UCV206G9gShu6AEvRWLeS0ww"},
    {"name": "Vicky_Benedetti",        "channel_id": "UC4lfe6uCawIT3Jbdq9h6Epg"},
    {"name": "Lucrezia_Cardini",       "channel_id": "UC7c9QRNwl231wG6dejklmNw"},
    {"name": "Marti_Cops",             "channel_id": "UCxlNthtlYn3rWyjA1XCOLuw"},
    {"name": "Leonardo_Spolli",        "channel_id": "UCPkAiMPhost6M2ZokqLYFww"},
    {"name": "Andrea_Mammoli",         "channel_id": "UCW1lSjHgT2Nii0-Ko1w7OGQ"},
    {"name": "Marco_Sarcone",          "channel_id": "UC42fBJ2P2bYbdPgMcheKPlQ"},
    {"name": "Luca_Pistolato",         "channel_id": "UCCU1rh7Utt89RsxKY6Phglw"},
    {"name": "Eleonora_Sabatino",      "channel_id": "UCNYpt5ZxzxQ_0oohD6jXFmg"},
]



def api_get(url: str, params: dict) -> dict | None:
    try:
        resp = requests.get(url, params=params, timeout=15)
        resp.raise_for_status()
        return resp.json()
    except requests.HTTPError as e:
        print(f"  [HTTP {e.response.status_code}] {url}")
        return None
    except Exception as e:
        print(f"  [ERRORE] {e}")
        return None


def get_all_videos(channel_id: str) -> list[dict]:
    videos = []
    next_page_token = None
    page = 1
    
    uploads_playlist_id = "UU" + channel_id[2:]
    date_from_dt = datetime.strptime(DATE_FROM, "%Y-%m-%dT%H:%M:%SZ")

    while True:
        params = {
            "part":       "snippet",
            "playlistId": uploads_playlist_id,
            "maxResults": 50,
            "key":        API_KEY,
        }
        if next_page_token:
            params["pageToken"] = next_page_token

        data = api_get("https://www.googleapis.com/youtube/v3/playlistItems", params)
        time.sleep(REQUEST_DELAY)

        if not data or "items" not in data:
            break
            
        stop_pagination = False

        for item in data["items"]:
            snippet = item.get("snippet", {})
            published_at_str = snippet.get("publishedAt", "")
            
            published_at_dt = datetime.strptime(published_at_str, "%Y-%m-%dT%H:%M:%SZ")
            
            if published_at_dt < date_from_dt:
                stop_pagination = True
                break
                
            videos.append({
                "video_id":     snippet["resourceId"]["videoId"],
                "title":        snippet.get("title", ""),
                "published_at": published_at_str,
            })

        print(f"    pagina {page}: trovati video (tot provvisorio: {len(videos)})")
        
        if stop_pagination:
            print("    -> Raggiunto il limite del 2020. Mi fermo.")
            break

        next_page_token = data.get("nextPageToken")
        if not next_page_token:
            break
            
        page += 1

    return videos


def get_comments(video_id: str, video_title: str, creator_name: str) -> list[dict]:
    comments = []
    next_page_token = None

    while len(comments) < MAX_COMMENTS_PER_VIDEO:
        params = {
            "part":       "snippet",
            "videoId":    video_id,
            "maxResults": 100,
            "textFormat": "plainText",
            "order":      "relevance",
            "key":        API_KEY,
        }
        if next_page_token:
            params["pageToken"] = next_page_token

        data = api_get(
            "https://www.googleapis.com/youtube/v3/commentThreads",
            params,
        )
        time.sleep(REQUEST_DELAY)

        if not data or "items" not in data:
            break

        for item in data["items"]:
            snippet = item["snippet"]["topLevelComment"]["snippet"]
            text = snippet.get("textDisplay", "").strip()

            # lunghezza minima
            if len(text) < MIN_COMMENT_CHARS:
                continue
                
            comments.append({
                "video_id":     video_id,
                "video_title":  video_title,
                "creator":      creator_name,
                "author":       snippet.get("authorDisplayName", ""),
                "text":         text,
                "like_count":   snippet.get("likeCount", 0),
                "published_at": snippet.get("publishedAt", ""),
                "reply_count":  item["snippet"].get("totalReplyCount", 0),
                "label_suggerita": creator_name
            })

        next_page_token = data.get("nextPageToken")
        if not next_page_token:
            break

    return comments


def main():
    os.makedirs(BASE_DIR, exist_ok=True)
    run_ts = datetime.now().isoformat()

    print(f"\n{'='*60}")
    print(f"YouTube scraper avviato: {run_ts}")
    print(f"Range date: {DATE_FROM[:10]} → {DATE_TO[:10]}")
    print(f"Creator: {len(creators)}")
    print(f"{'='*60}")

    global_stats = []

    for creator in creators:
        name       = creator["name"]
        channel_id = creator["channel_id"]

        print(f"\n{'─'*60}")
        print(f"[{name}]")

        creator_dir = os.path.join(BASE_DIR, name)
        os.makedirs(creator_dir, exist_ok=True)

        print(f"  Recupero video dal {DATE_FROM[:10]} ad oggi…")
        videos = get_all_videos(channel_id)
        print(f"  → {len(videos)} video nel range")

        if not videos:
            print("  Nessun video trovato — salto")
            continue

        all_comments = []
        for i, video in enumerate(videos, 1):
            print(f"  [{i:3d}/{len(videos)}] {video['title'][:52]}…")
            comments = get_comments(video["video_id"], video["title"], name)
            all_comments.extend(comments)
            print(f"         {len(comments)} commenti validi")

        print(f"\n  TOTALE commenti validi: {len(all_comments)}")

        output = {
            "meta": {
                "creator":        name,
                "channel_id":     channel_id,
                "scraped_at":     run_ts,
                "date_from":      DATE_FROM,
                "date_to":        DATE_TO,
                "total_videos":   len(videos),
                "total_comments": len(all_comments),
            },
            "comments": all_comments,
        }

        file_path = os.path.join(creator_dir, f"{name}_comments.json")
        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(output, f, ensure_ascii=False, indent=2)

        print(f"  ✓ Salvato: {file_path}")
        global_stats.append({
            "creator":        name,
            "total_videos":   len(videos),
            "total_comments": len(all_comments),
        })

    print(f"\n{'='*60}")
    print("RIEPILOGO FINALE")
    print(f"{'─'*60}")
    total = 0
    for s in global_stats:
        print(
            f"  {s['creator']:<30} "
            f"{s['total_videos']:>4} video  "
            f"{s['total_comments']:>6} commenti"
        )
        total += s["total_comments"]
    print(f"{'─'*60}")
    print(f"  TOTALE: {total} commenti raccolti")
    print(f"{'='*60}\n")


if __name__ == "__main__":
    main()