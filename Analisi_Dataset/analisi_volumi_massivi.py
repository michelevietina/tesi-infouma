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

colonna_sorgente = 'creator' 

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

# ==========================================
# CAMBIAMENTO: Top 10 per VOLUME di commenti
# ==========================================
# Ordiniamo per totale commenti decrescente e prendiamo i primi 10
top_10_per_volume = tabella_yt_completa.sort_values(by='Totale_Commenti', ascending=False).head(10)

# Per visualizzarli correttamente dal più grande al più piccolo in un barh, li invertiamo con ascending=True per il plot
top_10_per_volume_plot = top_10_per_volume.sort_values(by='Totale_Commenti', ascending=True)

print("\n--- TOP 10 CREATOR YOUTUBE PER VOLUME DI COMMENTI ---")
print(top_10_per_volume_plot[['Totale_Commenti', 'Tossicità_Totale_%']].round(2))

# ==========================================
# GENERAZIONE DEL GRAFICO TRASPARENTE
# ==========================================
plt.figure(figsize=(15, 10))
# Usiamo un colore diverso (es. blu/azzurro o neutro, es. '#3498db') per distinguerlo dal grafico delle percentuali pure
barre = plt.barh(top_10_per_volume_plot.index, top_10_per_volume_plot['Tossicità_Totale_%'], color='#3498db', edgecolor='black', linewidth=0.8)

# Scriviamo chiaramente sia la percentuale che il totale dei commenti affinché il grafico sia trasparente e rigoroso
for barra, (indice, riga) in zip(barre, top_10_per_volume_plot.iterrows()):
    largh = barra.get_width()
    # Mostriamo sia la percentuale di tossicità che il volume enorme di commenti assoluti
    nota_volume = f" (Tot: {int(riga['Totale_Commenti']):,} comm.)".replace(",", ".")
    testo = f"{largh:.1f}%{nota_volume}"
    plt.text(largh + 0.3, barra.get_y() + barra.get_height()/2, testo, 
             va='center', ha='left', fontsize=9, fontweight='bold', color='#2c3e50')

plt.xlim(0, max(top_10_per_volume_plot['Tossicità_Totale_%']) * 1.55)
plt.title('Tasso di Tossicità dei Top 10 Creator YouTube per Volume di Commenti', fontsize=12, fontweight='bold', pad=15)
plt.xlabel('Percentuale di contenuti problematici [%]', fontsize=10)
plt.ylabel('Creator YouTube (Top per Traffico)', fontsize=10)
plt.grid(axis='x', linestyle='--', alpha=0.7)
plt.tight_layout()

output_grafico = "youtube_tossicita_per_volume.png"
plt.savefig(output_grafico, dpi=500, bbox_inches='tight')
print(f"\nGrafico salvato con successo come '{output_grafico}'!")

plt.show()