import pandas as pd
from transformers import pipeline
from tqdm import tqdm

def main():
    file_input = "Reddit_Comments_Piatto.parquet"
    file_output = "Reddit_Analizzato.parquet"

    print(f"⏳ Caricamento del dataset {file_input}...")
    df = pd.read_parquet(file_input)

    # Inizializziamo il modello Transformer (assicurati sia lo stesso di YT)
    nome_modello = "IMSyPP/hate_speech_it" 
    
    print(f"🤖 Inizializzazione del modello '{nome_modello}'...")
    classificatore = pipeline("text-classification", model=nome_modello, truncation=True, max_length=512)

    print(f"🚀 Inizio classificazione di {len(df)} commenti. Mettiti comodo...")
    
    # Creiamo DUE liste vuote: una per le etichette e una per i punteggi
    risultati_labels = []
    risultati_scores = []
    
    for testo in tqdm(df['text'], desc="Analisi in corso"):
        try:
            # Se il testo è vuoto, assegniamo 'acceptable' e uno score di 0.0 (non valutato)
            if not testo or pd.isna(testo):
                risultati_labels.append("acceptable")
                risultati_scores.append(0.0)
            else:
                # Il modello restituisce un dizionario es. {'label': 'offensive', 'score': 0.98}
                risultato = classificatore(str(testo))[0]
                risultati_labels.append(risultato['label'])
                risultati_scores.append(risultato['score'])
        except Exception as e:
            risultati_labels.append("acceptable")
            risultati_scores.append(0.0)

    # Assegniamo le due liste alle rispettive colonne
    df['hate_label'] = risultati_labels
    df['hate_score'] = risultati_scores

    # Salvataggio
    df.to_parquet(file_output, index=False)
    print(f"\n🎉 Finito! Dataset analizzato e salvato in: {file_output}")

if __name__ == "__main__":
    main()