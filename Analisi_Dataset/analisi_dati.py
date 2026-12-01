import pandas as pd
import matplotlib.pyplot as plt
from pathlib import Path

# MODIFICA 1: Ingrandisce tutti i testi di base del grafico
plt.rcParams.update({'font.size': 14})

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

# 2. Calcolo pulito usando le nuove stringhe descrittive
df_macro = df['hate_label_testo'].value_counts().reset_index()
df_macro.columns = ['hate_label', 'Numero_Commenti']

# Calcolo della percentuale sul totale
totale_righe = df_macro['Numero_Commenti'].sum()
df_macro['Percentuale_%'] = (df_macro['Numero_Commenti'] / totale_righe) * 100

print("\n--- DISTRIBUZIONE COMPLESSIVA DELLE ETICHETTE DI TOSSICITÀ ---")
print(df_macro)

# 3. Generazione del grafico a torta pulito (senza testi sovrapposti)
plt.figure(figsize=(10, 7))

# Palette colori accademica
colori_personalizzati = ['#2b5b84', '#e67e22', '#e74c3c', '#900c3f']

# Disegniamo la torta SENZA autopct (niente percentuali sovrapposte dentro le fette)
wedges, texts = plt.pie(
    df_macro['Numero_Commenti'],
    startangle=140,
    colors=colori_personalizzati,
    wedgeprops={'edgecolor': 'white', 'linewidth': 1.5}
)

# Creiamo una legenda dettagliata che contiene Nome, Valore assoluto e Percentuale
plt.legend(
    wedges, 
    # MODIFICA 2: Aggiunto replace(',', '.') per la formattazione italiana delle migliaia
    [f"{label}: {val:,} ({pct:.1f}%)".replace(',', '.') for label, val, pct in zip(df_macro['hate_label'], df_macro['Numero_Commenti'], df_macro['Percentuale_%'])],
    title="Classi di Tossicità",
    loc="center left",
    bbox_to_anchor=(0.95, 0.5), # MODIFICA 3: Avvicina la legenda alla torta per togliere spazio bianco inutile
    fontsize=16,                # Ingrandito da 11 a 14
    title_fontsize=18           # Ingrandito da 12 a 16
)

# MODIFICA 4: Ingrandito il font del titolo da 14 a 18
plt.title('Distribuzione percentuale delle classi di tossicità sull\'intero Corpus', fontsize=18, fontweight='bold', pad=20)
plt.tight_layout()

# MODIFICA 5: Salvataggio in PDF vettoriale invece di PNG
output_grafico = "macro_distribuzione_tossicita_torta.png"
plt.savefig(output_grafico, format='png', dpi=400, bbox_inches='tight')
print(f"\nGrafico a torta macro salvato con successo come '{output_grafico}'!")

plt.show()