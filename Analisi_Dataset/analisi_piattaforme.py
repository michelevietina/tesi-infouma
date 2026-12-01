import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from pathlib import Path


plt.rcParams.update({'font.size':14})

# 1. Caricamento del dataset unito
percorso_dataset = Path(r"C:\Users\mikyv\Desktop\tesi-infouma\YouTube\Dataset_Unito_Analizzato.parquet")
df = pd.read_parquet(percorso_dataset)

# 2. Mappatura etichette
mappa_etichette = {
    "LABEL_0": "Accettabile",
    "LABEL_1": "Inappropriato",
    "LABEL_2": "Offensivo",
    "LABEL_3": "Violento",
}
df['hate_label_testo'] = df['hate_label'].map(mappa_etichette)
df['is_tossico'] = df['hate_label_testo'] != 'Accettabile'

# 3. Distinzione della piattaforma
def individua_piattaforma(valore):
    valore_str = str(valore).lower()
    if 'r/' in valore_str or 'reddit' in valore_str:
        return 'Reddit'
    else:
        return 'YouTube'

df['piattaforma'] = df['creator'].apply(individua_piattaforma)

# 4. Calcolo delle metriche percentuali di tossicità
confronto_tossicità = df.groupby('piattaforma')['is_tossico'].mean().reset_index()
confronto_tossicità['Tossicita_Percentuale'] = confronto_tossicità['is_tossico'] * 100

print("=== RISULTATI FASE 1: Tasso di Tossicità per Piattaforma ===")
print(confronto_tossicità[['piattaforma', 'Tossicita_Percentuale']].to_string(index=False))

# 5. Generazione dell'istogramma verticale
plt.figure(figsize=(9, 7))
sns.set_theme(style="whitegrid", font_scale=1.3)

ax = sns.barplot(
    data=confronto_tossicità, 
    x='piattaforma', 
    y='Tossicita_Percentuale', 
    palette=['#3498db', '#e74c3c'], 
    alpha=0.9
)

plt.title("Confronto Cross-Platform: Tasso Medio di Tossicità", fontsize=18, fontweight='bold', pad=15)
plt.xlabel("Piattaforma", fontsize=16, labelpad=10)
plt.ylabel("Tossicità Media (%)", fontsize=16, labelpad=10)

plt.xticks(fontsize=16, fontweight='bold')
plt.yticks(fontsize=14)

plt.ylim(0, max(confronto_tossicità['Tossicita_Percentuale']) * 1.2 if not confronto_tossicità.empty else 100)

# Etichette con i valori percentuali sopra le barre
for p in ax.patches:
    height = p.get_height()
    ax.annotate(f"{height:.2f}%",
                (p.get_x() + p.get_width() / 2., height),
                ha='center', va='bottom', 
                fontsize=14, fontweight='bold',
                xytext=(0, 4), 
                textcoords='offset points')

plt.tight_layout()

# Salvataggio del grafico
output_grafico_1 =("Confronto_Tossicita_Piattaforme.png")
plt.savefig(output_grafico_1, dpi=400, bbox_inches='tight')
plt.show()

print(f"\nGrafico Fase 1 salvato in: {output_grafico_1}")