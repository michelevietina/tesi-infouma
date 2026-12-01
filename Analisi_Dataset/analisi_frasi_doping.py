import pandas as pd
from pathlib import Path

df = pd.read_parquet(Path(r"C:\Users\mikyv\Desktop\tesi-infouma\YouTube\Dataset_Unito_Analizzato.parquet"))
mappa_etichette = {
    "LABEL_0": "Accettabile",
    "LABEL_1": "Inappropriato",
    "LABEL_2": "Offensivo",
    "LABEL_3": "Violento"
}
df['hate_label_testo'] = df['hate_label'].map(mappa_etichette)
df_toxic = df[df['hate_label_testo'].isin(["Inappropriato", "Offensivo", "Violento"])].copy()

parole_doping = ["bombe", "bombette", "dopatissimo"]
pattern_doping = '|'.join(parole_doping)
commenti_doping = df_toxic[df_toxic['text'].str.contains(pattern_doping, case=False, na=False)].copy()

for i, testo in enumerate(commenti_doping['text'], 1):
    print(f"[{i}] {testo}\n")