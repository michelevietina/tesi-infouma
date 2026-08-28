import pandas as pd
import os
from transformers import pipeline
from tqdm import tqdm # Per la barra di caricamento

# 1. PARAMETRI INIZIALI
FILE_DATASET = "Dataset_Completo_YT.parquet"
CARTELLA_RISULTATI = "risultati_modello"
DIMENSIONE_BLOCCO = 500 # Analizza 500 commenti alla volta

# Crea la cartella per i salvataggi parziali se non esiste
os.makedirs(CARTELLA_RISULTATI, exist_ok=True)

# 2. CARICAMENTO DATI
print("Caricamento dataset...")
df = pd.read_parquet(FILE_DATASET)

# Pulizia di sicurezza: rimuoviamo righe senza testo
df = df.dropna(subset=['text'])
df = df[df['text'].str.strip() != '']
totale_righe = len(df)

# 3. INIZIALIZZAZIONE DEL MODELLO
print("Scaricamento/Caricamento del modello Hugging Face in corso...")
# truncation=True evita che il modello vada in crash se un commento è troppo lungo (oltre 512 token)
classificatore = pipeline(
    "text-classification", 
    model="IMSyPP/hate_speech_it", 
    truncation=True, 
    max_length=512
)

# 4. ELABORAZIONE A BLOCCHI
print(f"Inizio analisi su {totale_righe} commenti...")

for i in tqdm(range(0, totale_righe, DIMENSIONE_BLOCCO), desc="Avanzamento"):
    file_output = os.path.join(CARTELLA_RISULTATI, f"batch_{i}.parquet")
    
    # Se il blocco è già stato fatto in passato (es. il pc si era riavviato), lo salta!
    if os.path.exists(file_output):
        continue
        
    # Estrae i 500 commenti correnti
    blocco = df.iloc[i : i + DIMENSIONE_BLOCCO].copy()
    testi = blocco['text'].tolist()
    
    # Passa i testi al modello (Questa è la parte che richiede tempo!)
    risultati = classificatore(testi)
    
    # Estrae l'etichetta (es. 'acceptable', 'offensive') e il punteggio di sicurezza
    blocco['hate_label'] = [res['label'] for res in risultati]
    blocco['hate_score'] = [res['score'] for res in risultati]
    
    # Salva questo piccolo blocco in formato Parquet
    blocco.to_parquet(file_output, index=False, engine="pyarrow")

print("\n Elaborazione completata! Tutti i commenti sono stati analizzati e salvati.")