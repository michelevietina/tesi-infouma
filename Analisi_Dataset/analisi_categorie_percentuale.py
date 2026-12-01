"""
Composizione percentuale delle macrocategorie tematiche, per etichetta di
tossicita' - VERSIONE LEGGERA: lavora esclusivamente sui 4 CSV di keyness
gia' compilati (colonna 'macrocategoria'), senza bisogno di riaprire il
dataset originale (.parquet). Le frequenze usate sono quelle gia' calcolate
da analisi_keyness_parole.py (colonna 'freq_target').

Per ciascuna etichetta, guarda SOLO all'interno del tossico: di tutta la
tossicita' "categorizzata" (cioe' le parole che rientrano in una delle
macrocategorie), che percentuale rappresenta ciascuna categoria?

NOTA METODOLOGICA: le macrocategorie sono costruite a partire da parole gia'
individuate tramite keyness lessicale (frequenza normalizzata tossico vs non
tossico), quindi ciascuna categoria e' per costruzione gia' caratteristica
del linguaggio tossico rispetto a quello ordinario. Questa analisi si
concentra percio' sulla composizione INTERNA della tossicita', non su un
nuovo confronto con il non tossico (gia' effettuato a livello lessicale).

NOTA SULLA COPERTURA: la percentuale e' calcolata sul totale delle parole
CATEGORIZZATE all'interno della Top 60 di ciascun file (non su tutto il
corpus): parole escluse, da verificare, o mai presenti nella Top 60 non
entrano nel calcolo. Viene riportata anche la percentuale di copertura
rispetto al totale della Top 60, per trasparenza sul limite del metodo.
"""

import pandas as pd
import matplotlib.pyplot as plt

# =========================================================
# 1. CARICAMENTO DEI 4 CSV COMPILATI
# =========================================================
percorsi_csv = {
    'Generale': "top60_parole_tossico_vs_accettabile.csv",
    'Inappropriato': "top60_parole_inappropriato.csv",
    'Offensivo': "top60_parole_offensivo.csv",
    'Violento': "top60_parole_violento.csv",
}

VALORI_DA_IGNORARE = {'', 'escludi', 'exclude', 'nan', 'da_verificare'}


def carica_e_filtra(percorso):
    try:
        df_csv = pd.read_csv(percorso)
    except FileNotFoundError:
        print(f"ATTENZIONE: file non trovato, salto: {percorso}")
        return None

    df_csv['macrocategoria'] = df_csv['macrocategoria'].astype(str).str.strip()
    totale_top60 = df_csv['freq_target'].sum()

    df_valide = df_csv[~df_csv['macrocategoria'].str.lower().isin(VALORI_DA_IGNORARE)]
    return df_valide, totale_top60


# =========================================================
# 2. COMPOSIZIONE PERCENTUALE PER ETICHETTA
# =========================================================
def composizione_percentuale(df_valide):
    per_categoria = df_valide.groupby('macrocategoria')['freq_target'].sum()
    totale_categorizzato = per_categoria.sum()
    righe = []
    for categoria, occorrenze in per_categoria.items():
        percentuale = (occorrenze / totale_categorizzato * 100) if totale_categorizzato else 0
        righe.append({
            'categoria': categoria,
            'occorrenze': int(occorrenze),
            'percentuale': round(percentuale, 2),
        })
    righe.sort(key=lambda x: x['percentuale'], reverse=True)
    return righe, totale_categorizzato


composizioni_per_etichetta = {}
righe_riepilogo_copertura = []
tutte_le_categorie = set()

for etichetta, percorso in percorsi_csv.items():
    risultato = carica_e_filtra(percorso)
    if risultato is None:
        continue
    df_valide, totale_top60 = risultato

    composizione, totale_categorizzato = composizione_percentuale(df_valide)
    composizioni_per_etichetta[etichetta] = composizione
    tutte_le_categorie.update(r['categoria'] for r in composizione)

    perc_copertura = round(totale_categorizzato / totale_top60 * 100, 2) if totale_top60 else 0
    righe_riepilogo_copertura.append({
        'etichetta': etichetta,
        'occorrenze_categorizzate': int(totale_categorizzato),
        'occorrenze_totali_top60': int(totale_top60),
        'perc_copertura_top60': perc_copertura,
    })

    pd.DataFrame(composizione).to_csv(f"composizione_percentuale_{etichetta.lower()}.csv", index=False)
    print(f"\n--- COMPOSIZIONE PERCENTUALE: {etichetta.upper()} ---")
    for r in composizione:
        print(f"{r['categoria']:<35}{r['occorrenze']:<10}{r['percentuale']:<8.2f}%")

riepilogo_copertura = pd.DataFrame(righe_riepilogo_copertura)
riepilogo_copertura.to_csv("copertura_categorizzazione.csv", index=False)
print("\n--- COPERTURA DELLA CATEGORIZZAZIONE (rispetto alla Top 60 di ciascun file) ---")
print(riepilogo_copertura.to_string(index=False))


# =========================================================
# 3. GRAFICO A BARRE IMPILATE AL 100%
# =========================================================
def grafico_composizione_stacked(composizioni_per_etichetta, categorie, nome_file):
    etichette = list(composizioni_per_etichetta.keys())

    # Ordine FISSO delle categorie (dal peso complessivo nel "Generale",
    # se presente, altrimenti alfabetico): così la stessa categoria occupa
    # sempre la stessa posizione/colore in ogni barra, rendendo il confronto
    # visivo tra etichette immediato invece di dover rincorrere i colori
    if 'Generale' in composizioni_per_etichetta:
        ordine_categorie = [r['categoria'] for r in composizioni_per_etichetta['Generale']]
        # Aggiunge eventuali categorie assenti dal "Generale" ma presenti altrove
        for cat in sorted(categorie):
            if cat not in ordine_categorie:
                ordine_categorie.append(cat)
    else:
        ordine_categorie = sorted(categorie)

    # Palette fissa: stessa categoria = stesso colore in ogni grafico che
    # genererai, anche rilanciando lo script con dati diversi
    cmap = plt.get_cmap('tab10')
    colori = {cat: cmap(i % 10) for i, cat in enumerate(ordine_categorie)}

    plt.rcParams.update({'font.size': 14})

    fig, ax = plt.subplots(figsize=(10, 8))
    base = [0] * len(etichette)

    SOGLIA_ETICHETTA_VISIBILE = 4.0  # % minima per scrivere il numero sulla fetta

    for categoria in ordine_categorie:
        valori = []
        for etichetta in etichette:
            lookup = {r['categoria']: r['percentuale'] for r in composizioni_per_etichetta[etichetta]}
            valori.append(lookup.get(categoria, 0))

        barre = ax.bar(etichette, valori, bottom=base, label=categoria, color=colori[categoria])

        # Scrive la percentuale al centro di ciascuna fetta, solo se abbastanza
        # grande da poter contenere il testo senza sovrapporsi
        for barra, valore, b in zip(barre, valori, base):
            if valore >= SOGLIA_ETICHETTA_VISIBILE:
                ax.text(barra.get_x() + barra.get_width() / 2, b + valore / 2,
                        f"{valore:.0f}%", ha='center', va='center',
                        fontsize=13, fontweight='bold', color='white')

        base = [b + v for b, v in zip(base, valori)]

    ax.set_ylabel('% della tossicità categorizzata', fontsize=15)
    ax.set_ylim(0, 100)
    ax.set_title('Composizione tematica dei commenti tossici, per etichetta', fontsize=17, pad=20)
    ax.tick_params(axis='x', labelsize=14)

    # Legenda sotto il grafico, su più righe, invece che a fianco: più leggibile
    # quando le etichette delle categorie sono lunghe
    ax.legend(loc='upper center', bbox_to_anchor=(0.5, -0.12), ncol=2, fontsize=12, frameon=False)

    fig.tight_layout()
    fig.savefig(nome_file, dpi=300, bbox_inches='tight')
    plt.close(fig)
    print(f"\nGrafico salvato: {nome_file}")


grafico_composizione_stacked(composizioni_per_etichetta, tutte_le_categorie,
                              "grafico_composizione_percentuale.png")

print("\nAnalisi completata (nessun accesso al dataset originale necessario).")