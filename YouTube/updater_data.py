import os
import json
import time
import requests
from datetime import datetime, timezone, timedelta

API_KEY = "INSERISCI_QUI_LA_TUA_CHIAVE" 
BASE_DIR = "dataset_youtube"
REQUEST_DELAY = 0.5
MAX_COMMENTS_PER_VIDEO = 200

def api_get(url: str, params: dict, max_retries: int = 3) -> dict | None:
    for attempt in range(1, max_retries + 1):
        try:
            resp = requests.get(url, params=params, timeout=20)
            resp.raise_for_status()
            return resp.json()
        except requests.exceptions.SSLError:
            print(f"  [ATTENZIONE] Rete caduta. Riprovo tra 3 secondi...")
            time.sleep(3)
        except requests.HTTPError as e:
            return None
        except requests.exceptions.RequestException as e:
            time.sleep(3)
    return None

def get_comments(video_id: str, video_title: str, creator_name: str) -> list[dict]:
    comments = []
    next_page_token = None
    while len(comments) < MAX_COMMENTS_PER_VIDEO:
        params = {
            "part": "snippet", "videoId": video_id, "maxResults": 100,
            "textFormat": "plainText", "order": "relevance", "key": API_KEY,
        }
        if next_page_token: params["pageToken"] = next_page_token
        data = api_get("https://www.googleapis.com/youtube/v3/commentThreads", params)
        time.sleep(REQUEST_DELAY)
        if not data or "items" not in data: break

        for item in data["items"]:
            snippet = item["snippet"]["topLevelComment"]["snippet"]
            text = snippet.get("textDisplay", "").strip()
            if len(text) < 30: continue
            comments.append({
                "video_id": video_id, "video_title": video_title,
                "creator": creator_name, "author": snippet.get("authorDisplayName", ""),
                "text": text, "like_count": snippet.get("likeCount", 0),
                "published_at": snippet.get("publishedAt", ""),
                "label_suggerita": creator_name
            })
        next_page_token = data.get("nextPageToken")
        if not next_page_token: break
    return comments

print("=== Avvio Updater YouTube Dataset (Versione Bulletproof) ===")
oggi_str = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

for root, dirs, files in os.walk(BASE_DIR):
    for file in files:
        if file.endswith("_comments.json"):
            full_path = os.path.join(root, file)
            
            with open(full_path, "r", encoding="utf-8") as f:
                dati = json.load(f)
                
            creator_name = dati["meta"]["creator"]
            channel_id = dati["meta"]["channel_id"]
            
            # MAGIA 1: Memorizziamo tutti gli ID dei video già presenti nel tuo file
            video_gia_scaricati = set([c["video_id"] for c in dati["comments"]])
            
            ultima_data_str = dati["meta"]["date_to"]
            # Diamo 14 giorni di "cuscinetto" per i video programmati 
            ultima_data_dt = datetime.strptime(ultima_data_str, "%Y-%m-%dT%H:%M:%SZ") - timedelta(days=14)
            
            print(f"\n[{creator_name}] Controllo video caricati di recente...")
            
            uploads_playlist_id = "UU" + channel_id[2:]
            nuovi_video = []
            next_page_token = None
            stop_ricerca = False
            
            while True:
                # MAGIA 2: Aggiungiamo 'contentDetails' alla chiamata per avere la vera data
                params = {
                    "part": "snippet,contentDetails", "playlistId": uploads_playlist_id,
                    "maxResults": 50, "key": API_KEY,
                }
                if next_page_token: params["pageToken"] = next_page_token
                api_data = api_get("https://www.googleapis.com/youtube/v3/playlistItems", params)
                time.sleep(REQUEST_DELAY)
                
                if not api_data or "items" not in api_data: break
                
                for item in api_data["items"]:
                    video_id = item["snippet"]["resourceId"]["videoId"]
                    
                    # Usiamo la VERA data di pubblicazione al pubblico
                    pub_str = item["contentDetails"]["videoPublishedAt"]
                    pub_dt = datetime.strptime(pub_str, "%Y-%m-%dT%H:%M:%SZ")
                    
                    # CONDIZIONE PRINCIPALE: Se abbiamo già questo video, ci fermiamo!
                    if video_id in video_gia_scaricati:
                        stop_ricerca = True
                        break
                        
                    # CONDIZIONE BACKUP: Ci fermiamo se andiamo troppo indietro nel tempo
                    if pub_dt <= ultima_data_dt:
                        stop_ricerca = True
                        break
                        
                    nuovi_video.append({
                        "video_id": video_id,
                        "title": item["snippet"].get("title", ""),
                    })
                
                if stop_ricerca: break
                next_page_token = api_data.get("nextPageToken")
                if not next_page_token: break
            
            if not nuovi_video:
                print("  -> Nessun video nuovo.")
                dati["meta"]["date_to"] = oggi_str
                with open(full_path, "w", encoding="utf-8") as f:
                    json.dump(dati, f, ensure_ascii=False, indent=2)
                continue
                
            print(f"  -> Trovati {len(nuovi_video)} NUOVI video! Inizio scaricamento commenti...")
            nuovi_commenti = []
            
            for video in nuovi_video:
                print(f"     Scarico: {video['title'][:40]}...")
                commenti_estratti = get_comments(video["video_id"], video["title"], creator_name)
                nuovi_commenti.extend(commenti_estratti)
                
            dati["comments"].extend(nuovi_commenti)
            dati["meta"]["date_to"] = oggi_str
            dati["meta"]["total_videos"] += len(nuovi_video)
            dati["meta"]["total_comments"] += len(nuovi_commenti)
            
            with open(full_path, "w", encoding="utf-8") as f:
                json.dump(dati, f, ensure_ascii=False, indent=2)
                
            print(f"  ✓ Aggiunti {len(nuovi_commenti)} commenti.")

print("\n=== Aggiornamento Globale Completato ===")