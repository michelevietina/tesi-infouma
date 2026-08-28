import pandas as pd
import os

CARTELLA_RISULTATI = "risultati_modello"
FILE_FINALE = "Dataset_Completo_Analizzato.parquet"

print("=== FASE 1: UNIONE DEI DATI ===")
tutti_i_file = [os.path.join(CARTELLA_RISULTATI, f) for f in os.listdir(CARTELLA_RISULTATI) if f.endswith('.parquet')]

print(f"Trovati {len(tutti_i_file)} blocchi. Inizio la lettura e fusione...")

lista_df = []
file_corrotti = []

# Usiamo un ciclo con "try/except" per proteggerci dai file rotti
for file in tutti_i_file:
    try:
        df_temp = pd.read_parquet(file)
        lista_df.append(df_temp)
    except Exception as e:
        print(f" Attenzione: Il file {file} è corrotto o vuoto. Lo ignoro.")
        file_corrotti.append(file)

# Se abbiamo trovato dati validi, li uniamo
if len(lista_df) > 0:
    df = pd.concat(lista_df, ignore_index=True)
    df.to_parquet(FILE_FINALE, index=False, engine="pyarrow")
    
    print(f"\n Fusione completata con successo!")
    print(f"Creato il file '{FILE_FINALE}' con {len(df)} commenti totali.")
    if len(file_corrotti) > 0:
        print(f"Sono stati ignorati {len(file_corrotti)} file corrotti su 1139.")
else:
    print("\n Errore: Nessun file valido trovato per la fusione.")

print("\n=== FASE 2: ESPLORAZIONE DEI RISULTATI ===")

# 1. TRADUZIONE DELLE ETICHETTE (Il dizionario magico)
# Mettiamo sia le versioni a numero che a stringa per essere sicuri al 100%
mappatura = {
    '0': 'acceptable', 0: 'acceptable', 'LABEL_0': 'acceptable',
    '1': 'inappropriate', 1: 'inappropriate', 'LABEL_1': 'inappropriate',
    '2': 'offensive', 2: 'offensive', 'LABEL_2': 'offensive',
    '3': 'violent', 3: 'violent', 'LABEL_3': 'violent'
}

# Creiamo una nuova colonna con le parole vere al posto dei numeri
df['etichetta_testo'] = df['hate_label'].map(mappatura)

# A. Vediamo la distribuzione generale
print("\n Distribuzione delle Etichette:")
distribuzione = df['etichetta_testo'].value_counts()
for label, conteggio in distribuzione.items():
    percentuale = (conteggio / len(df)) * 100
    print(f"- {label}: {conteggio} ({percentuale:.1f}%)")

# B. Classifica della Tossicità
print("\n Classifica dei Creator con più commenti tossici (Inappropriate, Offensive, Violent):")
# Adesso è facilissimo: se il testo NON è 'acceptable', è tossico
df['is_toxic'] = df['etichetta_testo'] != 'acceptable'
tossicita_creator = df.groupby('creator')['is_toxic'].mean() * 100
tossicita_ordinata = tossicita_creator.sort_values(ascending=False)
print(tossicita_ordinata.head(10))

# C. I commenti più estremi separati per categoria
print("\n I 3 commenti più 'OFFENSIVI' (Insulti):")
offensivi = df[df['etichetta_testo'] == 'offensive'].sort_values(by='hate_score', ascending=False).head(3)

if len(offensivi) > 0:
    for i, row in offensivi.iterrows():
        print(f"[{row['creator']}] (Score: {row['hate_score']:.2f}) -> {row['text']}")
else:
    print("Nessun commento offensivo trovato.")


print("\n I 3 commenti più 'VIOLENTI' (Minacce/Odio estremo):")
violenti = df[df['etichetta_testo'] == 'violent'].sort_values(by='hate_score', ascending=False).head(3)

if len(violenti) > 0:
    for i, row in violenti.iterrows():
        print(f"[{row['creator']}] (Score: {row['hate_score']:.2f}) -> {row['text']}")
else:
    print("Nessun commento violento trovato (meglio così!).")