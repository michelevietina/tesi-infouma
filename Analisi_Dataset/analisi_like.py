import pandas as pd
import matplotlib.pyplot as plt
from pathlib import Path

# 1. Percorso del dataset
percorso_dataset = Path(r"C:\Users\mikyv\Desktop\tesi-infouma\YouTube\Dataset_Unito_Analizzato.parquet")

print("Caricamento del dataset unito in corso...")
df = pd.read_parquet(percorso_dataset)

# 2. Mappatura delle etichette testuali della tossicità
mappa_etichette = {
    "LABEL_0": "Accettabile",
    "LABEL_1": "Inappropriato",
    "LABEL_2": "Offensivo",
    "LABEL_3": "Violento",
}
df['hate_label_testo'] = df['hate_label'].map(mappa_etichette)

# 3. Identificazione della piattaforma basata sulla colonna 'creator'
def individua_piattaforma(valore):
    valore_str = str(valore).lower()
    if 'r/' in valore_str or 'reddit' in valore_str:
        return 'Reddit'
    else:
        return 'YouTube'

# Crea la colonna 'piattaforma' analizzando la colonna 'creator'
df['piattaforma'] = df['creator'].apply(individua_piattaforma)

# 4. Calcolo delle statistiche di gradimento (Media, Mediana e Numero di commenti)
tabella_risultati = df.groupby(['piattaforma', 'hate_label_testo'])['like_count'].agg(
    Media_Likes='mean',
    Mediana_Likes='median',
    Totale_Commenti='count'
).reset_index()

print("\n--- RISULTATI ANALISI GRADIMENTO PER TOSSICITÀ ---")
print(tabella_risultati.to_string(index=False))

# ==========================================
# 5. GENERAZIONE E SALVATAGGIO DELLA TABELLA COME IMMAGINE
# ==========================================

# Arrotondiamo i valori numerici per una pulizia visiva ottimale
tabella_risultati['Media_Likes'] = tabella_risultati['Media_Likes'].round(2)
tabella_risultati['Mediana_Likes'] = tabella_risultati['Mediana_Likes'].round(1)

# Ordiniamo le etichette per coerenza logica e visiva
ordine_etichette = ['Accettabile', 'Inappropriato', 'Offensivo', 'Violento']
tabella_risultati['hate_label_testo'] = pd.Categorical(
    tabella_risultati['hate_label_testo'], categories=ordine_etichette, ordered=True
)
tabella_risultati = tabella_risultati.sort_values(by=['piattaforma', 'hate_label_testo'])

# Creazione della figura con matplotlib
fig, ax = plt.subplots(figsize=(8, 3.5))
ax.axis('off')
ax.axis('tight')

col_labels = ['Piattaforma', 'Livello di Tossicità', 'Media (Like/Upvote)', 'Mediana', 'Totale Commenti']
cell_values = tabella_risultati.values

# Disegno della tabella grafica
table = ax.table(
    cellText=cell_values,
    colLabels=col_labels,
    loc='center',
    cellLoc='center'
)

table.auto_set_font_size(False)
table.set_fontsize(10)
table.scale(1, 1.4) # Regola l'altezza delle celle

# Coloriamo l'intestazione di blu (coerente con gli altri grafici)
for key, cell in table.get_celld().items():
    if key[0] == 0:
        cell.set_facecolor('#3498db')
        cell.set_text_props(color='white', fontweight='bold')

plt.title("Distribuzione del gradimento e dei volumi per categoria di tossicità", fontsize=11, fontweight='bold', pad=15)
plt.tight_layout()

# Creazione della cartella 'immagini' (se non esiste) e salvataggio
output_cartella = Path(r"C:\Users\mikyv\Desktop\tesi-infouma\YouTube\immagini")
output_cartella.mkdir(parents=True, exist_ok=True)
output_file = output_cartella / "Tabella_Gradimento.png"

plt.savefig(output_file, dpi=300, bbox_inches='tight')
plt.show()

print(f"\nTabella salvata con successo in: {output_file}")