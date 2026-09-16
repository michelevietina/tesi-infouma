import pandas as pd
import matplotlib.pyplot as plt 
import nltk
import emoji
from nltk.tokenize import word_tokenize, sent_tokenize
from nltk.corpus import stopwords
from nltk.stem import SnowballStemmer
from collections import Counter
from pathlib import Path

percorso_dataset = Path(r"C:\Users\mikyv\Desktop\tesi-infouma\YouTube\Dataset_Unito_Analizzato.parquet")
df = pd.read_parquet(percorso_dataset)

mappa_etichette = {
    "LABEL_0": "Accettabile",
    "LABEL_1": "Inappropriato",
    "LABEL_2": "Offensivo",
    "LABEL_3": "Violento",
}
df['hate_label_testo'] = df['hate_label'].map(mappa_etichette)

#
colonna_sorgente ='creator'
def individua_piattaforma(valore):
    valore_str = str(valore).lower()
    if 'r/' in valore_str or 'reddit' in valore_str:
        return 'Reddit'
    else:
        return 'YouTube'

df['piattaforma'] = df[colonna_sorgente].apply(individua_piattaforma)
print(df["piattaforma"].value_counts())

#differenziazione tra commenti tossici e non tossici
toxic_labels = ['Inappropriato', 'Offensivo', 'Violento']
df_toxic = df[df['hate_label_testo'].isin(toxic_labels)].copy()
df_non_toxic = df[df['hate_label_testo'] == 'Accettabile'].copy()


#codice per le metriche (analisi 1)
def conta_maiuscole_anomale(testo):
    testo = str(testo)
    totale_maiuscole = sum(1 for c in testo if c.isupper())
 
    #specificare la lingua italiana per una segmentazione corretta
    frasi = sent_tokenize(testo, language='italian')
 
    maiuscole_grammaticali = 0
    for frase in frasi:
        frase_pulita = frase.strip()
        if frase_pulita and frase_pulita[0].isupper():
            maiuscole_grammaticali += 1
 
    maiuscole_extra = totale_maiuscole - maiuscole_grammaticali
    return max(0, maiuscole_extra)
 
 
def conta_parole_valide(testo):
    # tokenizzazione italiana + filtro punteggiatura (isalpha esclude . , ! ... )
    tokens = word_tokenize(str(testo).lower(), language='italian')
    return len([t for t in tokens if t.isalpha()])
 
 
def conta_emoji(testo):
    # Le emoji sono spesso marcatori di derisione/sfottò nel dominio bodybuilding
    return emoji.emoji_count(str(testo))
 
 
def aggiungi_metriche_strutturali(dataframe):
    dataframe = dataframe.copy()
    dataframe['char_count'] = dataframe['text'].astype(str).apply(len)
    dataframe['word_count'] = dataframe['text'].astype(str).apply(conta_parole_valide)
    dataframe['caps_count'] = dataframe['text'].apply(conta_maiuscole_anomale)
    dataframe['exclamation_count'] = dataframe['text'].astype(str).apply(lambda x: x.count('!'))
    dataframe['emoji_count'] = dataframe['text'].apply(conta_emoji)
    # +1 al denominatore per evitare divisioni per zero su commenti senza parole valide.
    dataframe['caps_rate'] = dataframe['caps_count'] / (dataframe['word_count'] + 1)
    dataframe['exclamation_rate'] = dataframe['exclamation_count'] / (dataframe['word_count'] + 1)
    dataframe['emoji_rate'] = dataframe['emoji_count'] / (dataframe['word_count'] + 1)
    return dataframe
 
 
df_toxic = aggiungi_metriche_strutturali(df_toxic)
 
metriche = ['char_count', 'word_count', 'caps_count', 'exclamation_count',
            'emoji_count', 'caps_rate', 'exclamation_rate', 'emoji_rate']
 
structural_stats = df_toxic.groupby('piattaforma')[metriche].mean()
print("\n--- METRICHE STRUTTURALI MEDIE DEI COMMENTI TOSSICI ---")
print(structural_stats)


structural_stats_rounded = structural_stats.round(2)

# 2. Creazione della figura e dell'asse
fig, ax = plt.subplots(figsize=(7, 3))
ax.axis('off')  # Nascondiamo gli assi classici dei grafici

# 3. Costruzione della tabella
tabella = ax.table(
    cellText=structural_stats_rounded.values,
    rowLabels=structural_stats_rounded.index,
    colLabels=structural_stats_rounded.columns,
    cellLoc='center',
    loc='center'
)

# 4. Stile della tabella
tabella.auto_set_font_size(False)
tabella.set_fontsize(11)
tabella.auto_set_column_width(col=list(range(len(structural_stats_rounded.columns)))) # Regoliamo la larghezza e l'altezza delle celle
tabella.scale(1, 2.5)

# Coloriamo le intestazioni di righe e colonne per un look accademico
for (row, col), cell in tabella.get_celld().items():
    if row == 0 or col == -1:
        cell.set_text_props(weight='bold', color='white')
        cell.set_facecolor('#2c3e50')  # Grigio scuro/blu per le intestazioni
    else:
        cell.set_facecolor('#ecf0f1')  # Grigio chiarissimo per le celle coi dati

# 5. Titolo e visualizzazione
plt.title("Confronto Metriche Strutturali: YouTube vs Reddit", fontweight='bold', pad=20, fontsize=14)
plt.tight_layout()

# Salva anche l'immagine in alta risoluzione se ti serve per la tesi
plt.savefig("tabella_metriche_strutturali.png", dpi=1100, bbox_inches='tight')

plt.show()