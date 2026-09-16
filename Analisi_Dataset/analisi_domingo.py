import pandas as pd
import matplotlib.pyplot as plt
from pathlib import Path

# Inserisci qui il percorso esatto del tuo dataset unito
percorso_dataset = Path(r"C:\Users\mikyv\Desktop\tesi-infouma\YouTube\Dataset_Unito_Analizzato.parquet")

print("Caricamento del dataset unito in corso...")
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

def individua_piattaforma(valore):
    valore_str = str(valore).lower()
    if 'r/' in valore_str or 'reddit' in valore_str:
        return 'Reddit'
    else:
        return 'YouTube'

df['piattaforma'] = df[colonna_sorgente].apply(individua_piattaforma)
df_youtube = df[df['piattaforma'] == 'YouTube']

creator_target = "Domingo_Poliandri"

df_casi_studio = df_youtube[df_youtube[colonna_sorgente].str.contains(creator_target)].copy()

colonna_titolo_video = "thread_title"

analisi_video = df_casi_studio.groupby([colonna_sorgente, colonna_titolo_video]).agg(
    Totale_Commenti_Video=('hate_label', 'count'),
    Commenti_Tossici_Video=('hate_label_testo', lambda x: (x != 'Accettabile').sum())
).reset_index()

# Calcoliamo la percentuale di tossicità per singolo video
analisi_video['Percentuale_Tossicità'] = (analisi_video['Commenti_Tossici_Video'] / analisi_video['Totale_Commenti_Video']) * 100

# Filtriamo i video con un minimo di significatività (es. almeno 15-20 commenti) per evitare distorsioni statistiche
soglia_minima_commenti = 20
video_significativi = analisi_video[analisi_video['Totale_Commenti_Video'] >= soglia_minima_commenti]


print(f" TOP VIDEO PIÙ TOSSICI PER: {creator_target}")
print(f"==========================================")
    
subset_creator = video_significativi[video_significativi[colonna_sorgente] == creator_target]
top_video = subset_creator.sort_values(by='Percentuale_Tossicità', ascending=False).head(10)
    
for idx, row in top_video.iterrows():
    print(f"• Titolo: {row[colonna_titolo_video]}")
    print(f"  -> CommentiTot: {row['Totale_Commenti_Video']} | Tossicità: {row['Percentuale_Tossicità']:.1f}%\n")

if not top_video.empty:
        # Ordiniamo in modo ascendente per farlo visualizzare correttamente dal basso verso l'alto nel grafico
        top_video_plot = top_video.sort_values(by='Percentuale_Tossicità', ascending=True)
        
        plt.figure(figsize=(12, 6))
        
        # Tronchiamo i titoli troppo lunghi per una perfetta leggibilità
        titoli_brevi = [str(t)[:60] + '...' if len(str(t)) > 60 else str(t) for t in top_video_plot[colonna_titolo_video]]
        
        # Disegniamo la linea del lollipop (il bastoncino)
        plt.hlines(y=titoli_brevi, xmin=0, xmax=top_video_plot['Percentuale_Tossicità'], color='#2c3e50', alpha=0.7, linewidth=2)
        
        # Disegniamo il punto in cima alla linea (il "lecca-lecca")
        plt.plot(top_video_plot['Percentuale_Tossicità'], titoli_brevi, "o", markersize=9, color='#d9534f', markeredgecolor='black', markeredgewidth=0.6)
        
        # Aggiungiamo i valori testuali accanto a ciascun pallino
        for i, (idx, row) in enumerate(top_video_plot.iterrows()):
            val = row['Percentuale_Tossicità']
            tot = int(row['Totale_Commenti_Video'])
            plt.text(val + 0.5, i, f"{val:.1f}% (Tot: {tot})", va='center', ha='left', fontsize=9, fontweight='bold', color='#2c3e50')
            
        plt.xlim(0, max(top_video_plot['Percentuale_Tossicità']) * 1.35)
        plt.title(f'Analisi Lollipop - Video con maggiore % di Tossicità ({creator_target})', fontsize=12, fontweight='bold', pad=15)
        plt.xlabel('Percentuale di contenuti ostili [%]', fontsize=10)
        plt.ylabel('Titolo del Video', fontsize=10)
        plt.grid(axis='x', linestyle='--', alpha=0.5)
        plt.tight_layout()
        
        nome_file = f"tossicita_lollipop_{creator_target}.png"
        plt.savefig(nome_file, dpi=500, bbox_inches='tight')
        print(f"-> Grafico Lollipop salvato con successo come '{nome_file}'!")
        plt.show()
else:
        print(f"Nessun dato sufficiente per generare il grafico di {creator_target}.")