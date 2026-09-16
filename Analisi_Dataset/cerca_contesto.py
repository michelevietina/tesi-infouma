"""
Estrae un campione di commenti reali contenenti termini specifici, per
verifica qualitativa manuale (uso letterale vs gergale vs figurato).

Uso: modifica la lista TERMINI_DA_VERIFICARE se vuoi controllare altre
parole, poi esegui lo script. Per ogni termine viene creato un CSV con
tutti i commenti che lo contengono (fino a un tetto massimo), pronti da
aprire e leggere in Excel.
"""

import pandas as pd
from nltk.tokenize import word_tokenize

percorso_dataset = r"C:\Users\mikyv\Desktop\tesi-infouma\YouTube\Dataset_Unito_Analizzato.parquet"
df = pd.read_parquet(percorso_dataset)

mappa_etichette = {
    "LABEL_0": "Accettabile",
    "LABEL_1": "Inappropriato",
    "LABEL_2": "Offensivo",
    "LABEL_3": "Violento",
}
df['hate_label_testo'] = df['hate_label'].map(mappa_etichette)

colonna_sorgente = 'creator'


def individua_piattaforma(valore):
    valore_str = str(valore).lower()
    if 'r/' in valore_str or 'reddit' in valore_str:
        return 'Reddit'
    else:
        return 'YouTube'


df['piattaforma'] = df[colonna_sorgente].apply(individua_piattaforma)


# --- Termini da verificare (match esatto sul token, non stemmizzato: vogliamo
# vedere l'uso preciso della forma scritta, non varianti flesse mischiate) ---
TERMINI_DA_VERIFICARE = ['bombe', 'canna', 'mascellone']
N_ESEMPI_MASSIMI = 40  # per ciascun termine, quanti commenti estrarre al massimo


def estrai_commenti_con_termine(dataframe, termine, n_esempi):
    esempi = []
    for _, riga in dataframe.iterrows():
        if len(esempi) >= n_esempi:
            break
        testo = riga['text']
        tokens = word_tokenize(str(testo).lower(), language='italian')
        if termine in tokens:
            esempi.append({
                'termine': termine,
                'piattaforma': riga.get('piattaforma', ''),
                'etichetta': riga.get('hate_label_testo', ''),
                'testo_commento': testo,
            })
    return esempi


for termine in TERMINI_DA_VERIFICARE:
    esempi = estrai_commenti_con_termine(df, termine, N_ESEMPI_MASSIMI)

    print(f"\n--- '{termine}': {len(esempi)} esempi estratti ---")
    if esempi:
        # Riepilogo rapido: in quali etichette compare di più il termine
        conteggio_etichette = pd.DataFrame(esempi)['etichetta'].value_counts()
        print(conteggio_etichette)

        pd.DataFrame(esempi).to_csv(f"verifica_{termine}.csv", index=False)
        print(f"Salvato in verifica_{termine}.csv")
    else:
        print("Nessun commento trovato con questo termine esatto.")

print("\nFatto. Apri i CSV generati e leggi i commenti per capire l'uso reale del termine.")