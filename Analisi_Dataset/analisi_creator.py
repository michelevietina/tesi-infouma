import pandas as pd
import matplotlib.pyplot as plt
from pathlib import Path

# Percorso del dataset unito
percorso_dataset = Path(r"C:\Users\mikyv\Desktop\tesi-infouma\YouTube\Dataset_Unito_Analizzato.parquet")

print("Caricamento del dataset in corso...")
df = pd.read_parquet(percorso_dataset)

# 1. Mappatura delle etichette testuali
mappa_etichette = {
    "LABEL_0": "Accettabile",
    "LABEL_1": "Inappropriato",
    "LABEL_2": "Offensivo",
    "LABEL_3": "Violento",
}
df['hate_label_testo'] = df['hate_label'].map(mappa_etichette)

colonna_sorgente = 'creator' # <-- Cambia se il nome della colonna è diverso

# 2. Separiamo YouTube da Reddit
def individua_piattaforma(valore):
    valore_str = str(valore).lower()
    if 'r/' in valore_str or 'reddit' in valore_str:
        return 'Reddit'
    else:
        return 'YouTube'

df['piattaforma'] = df[colonna_sorgente].apply(individua_piattaforma)
df_youtube = df[df['piattaforma'] == 'YouTube']

# 3. Creazione della tabella di contingenza completa senza escludere nessuno
tabella_yt = pd.crosstab(df_youtube[colonna_sorgente], df_youtube['hate_label_testo'], normalize='index') * 100
totale_yt = df_youtube[colonna_sorgente].value_counts().rename('Totale_Commenti')
tabella_yt_completa = pd.concat([totale_yt, tabella_yt], axis=1)

# Somma delle categorie problematiche
colonne_tossiche = [c for c in ['Inappropriato', 'Offensivo', 'Violento'] if c in tabella_yt_completa.columns]
tabella_yt_completa['Tossicità_Totale_%'] = tabella_yt_completa[colonne_tossiche].sum(axis=1)

# Prendiamo i top 10 per percentuale di tossicità PURA (includendo anche i piccoli canali, per evidenziare il fenomeno)
top_10_tossici = tabella_yt_completa.sort_values(by='Tossicità_Totale_%', ascending=True).tail(10)

print("\n--- TOP 10 CREATOR YOUTUBE PER % DI TOSSICITÀ (Senza filtri) ---")
print(top_10_tossici[['Totale_Commenti', 'Accettabile', 'Tossicità_Totale_%']].round(2))

# ==========================================
# GENERAZIONE DEL GRAFICO TRASPARENTE
# ==========================================
plt.figure(figsize=(15, 10))
barre = plt.barh(top_10_tossici.index, top_10_tossici['Tossicità_Totale_%'], color='#d9534f', edgecolor='black', linewidth=0.8)

# Scriviamo chiaramente sia la percentuale che il totale dei commenti affinché il grafico sia trasparente e rigoroso
for barra, (indice, riga) in zip(barre, top_10_tossici.iterrows()):
    largh = barra.get_width()
    # Evidenziamo visivamente se il canale ha pochi commenti (es. < 30) per discuterne in tesi
    nota_volume = f" (Tot: {int(riga['Totale_Commenti'])} comm.)"
    testo = f"{largh:.1f}%{nota_volume}"
    plt.text(largh + 0.5, barra.get_y() + barra.get_height()/2, testo, 
             va='center', ha='left', fontsize=9, fontweight='bold', color='#2c3e50')

plt.xlim(0, max(top_10_tossici['Tossicità_Totale_%']) * 1.45)
plt.title('Creator YouTube con più alta percentuale di Tossicità', fontsize=12, fontweight='bold', pad=15)
plt.xlabel('Percentuale di contenuti problematici [%]', fontsize=10)
plt.ylabel('Creator YouTube', fontsize=10)
plt.grid(axis='x', linestyle='--', alpha=0.7)
plt.tight_layout()

output_grafico = "youtube_tossicita_completo.png"
plt.savefig(output_grafico, dpi=500, bbox_inches='tight')
print(f"\nGrafico salvato con successo come '{output_grafico}'!")

plt.show()