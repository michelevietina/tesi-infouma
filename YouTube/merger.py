import pandas as pd
from pathlib import Path


percorso_reddit = Path(r"C:\Users\ACER\Desktop\Scraper_Reddit")
file_reddit = percorso_reddit / "Reddit_Analizzato.parquet"

if not file_reddit.exists():
    raise FileNotFoundError(f"Impossibile trovare il file")

print("File trovati!")

df_yt = pd.read_parquet("Dataset_Completo_Analizzato.parquet")
df_reddit = pd.read_parquet(file_reddit)

df_reddit = df_reddit.rename(columns={"score": "like_count", "post_correlato": "thread_title" })
if "creator" not in df_reddit.columns:
    df_reddit["creator"] = df_reddit["source"]


df_yt = df_yt.rename(columns={"video_title":"thread_title"})

colonne_finali = ["video_id", "thread_title", "creator", "author", "text", "like_count", "hate_label", "hate_score"]

df_yt_clean = df_yt[[col for col in colonne_finali if col in df_yt.columns]]
df_reddit_clean = df_reddit[[col for col in colonne_finali if col in df_reddit.columns]]

print(" Unione dei dataset...")
df_completo = pd.concat([df_yt_clean, df_reddit_clean], ignore_index=True)
df_completo = df_completo.dropna(subset=['text'])

file_output = Path("Dataset_Unito_Analizzato.parquet")
df_completo.to_parquet(file_output, index=False)

