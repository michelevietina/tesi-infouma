import json
import pandas as pd
from pathlib import Path

def comments_tree(lista_commenti, subreddit, post_title):
    righe = []
    for c in lista_commenti:
        righe.append({
            "id": c.get("id", ""),
            "text": c.get("body", ""),
            "author":c.get("author", ""),
            "source":f"r/{subreddit}",
            "score": c.get("score", 0),
            "post_correlato": post_title

        })
        risposte = c.get("replies",[])
        if risposte:
            righe.extend(comments_tree(risposte, subreddit, post_title))

    return righe

def main():
    file_js = Path("output_js/data_001.js")

    if not file_js.exists():
        print(f"Errore: il file {file_js} non è stato trovato")
        return
    

    testo_file =file_js.read_text(encoding="utf-8")

    json_pulito = testo_file.replace("const BB_DATA = ", "").strip().rstrip(";")

    dati_reddit = json.loads(json_pulito)
    posts = dati_reddit.get("posts", [])

    
    
    tutti_i_commenti = []

    for post in posts:
        subreddit = post.get("subreddit", "unknown")
        titolo_post = post.get("title", "")
        albero_commenti = post.get("comments", [])

        commenti_piatti = comments_tree(albero_commenti, subreddit, titolo_post)
        tutti_i_commenti.extend(commenti_piatti)
    

    df_reddit = pd.DataFrame(tutti_i_commenti)
    df_reddit = df_reddit.dropna(subset=["text"])
    df_reddit = df_reddit[df_reddit["text"].str.strip() != ""]

    file_output = "Reddit_Comments_Piatto.parquet"
    df_reddit.to_parquet(file_output, index=False)


if __name__ == "__main__":
    main()

