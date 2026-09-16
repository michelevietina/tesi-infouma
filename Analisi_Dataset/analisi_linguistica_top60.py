
import pandas as pd
from nltk.tokenize import word_tokenize
from nltk.corpus import stopwords
from nltk.stem import SnowballStemmer
from collections import Counter
 
# Scaricare le risorse NLTK necessarie (basta eseguirlo una volta)
# nltk.download('punkt')
# nltk.download('punkt_tab')
# nltk.download('stopwords')
 
 
# =========================================================
# 1. CARICAMENTO DATI E PREPARAZIONE DEI SOTTOINSIEMI
# =========================================================
percorso_dataset = r"C:\Users\mikyv\Desktop\tesi-infouma\YouTube\Dataset_Unito_Analizzato.parquet"
df = pd.read_parquet(percorso_dataset)
 
mappa_etichette = {
    "LABEL_0": "Accettabile",
    "LABEL_1": "Inappropriato",
    "LABEL_2": "Offensivo",
    "LABEL_3": "Violento",
}
df['hate_label_testo'] = df['hate_label'].map(mappa_etichette)
 
toxic_labels = ['Inappropriato', 'Offensivo', 'Violento']
df_accettabile = df[df['hate_label_testo'] == 'Accettabile'].copy()
df_toxic = df[df['hate_label_testo'].isin(toxic_labels)].copy()
 
print(f"Totale commenti Accettabili (riferimento): {len(df_accettabile)}")
print(df_toxic['hate_label_testo'].value_counts())
print("Attenzione: se un'etichetta ha pochissimi commenti, i risultati calcolati "
      "su di essa vanno interpretati con cautela.\n")
 
 
# =========================================================
# 2. STRUMENTI PER LA KEYNESS LESSICALE
# =========================================================
all_stopwords = set(stopwords.words('italian')).union(set(stopwords.words('english')))
extra_stopwords = {'http', 'https', 'com', 'www', 'video', 'youtube', 'reddit', 'pi', 'cm'}
all_stopwords = all_stopwords.union(extra_stopwords)
 
stemmer = SnowballStemmer("italian")
 
 
def costruisci_corpus_stemmato(text_series):
    """Tokenizza, filtra stopword/punteggiatura, riduce a radice.
    Ritorna la lista delle radici (corpus) e un dizionario radice -> Counter
    delle forme originali (per mostrare la parola leggibile in tabella)."""
    parole = []
    forme_originali = {}
    for testo in text_series.dropna():
        tokens = [t for t in word_tokenize(str(testo).lower(), language='italian')
                  if t.isalpha() and len(t) > 2 and t not in all_stopwords]
        for token in tokens:
            radice = stemmer.stem(token)
            parole.append(radice)
            forme_originali.setdefault(radice, Counter())[token] += 1
    return parole, forme_originali
 
 
def keyness_parole(corpus_target, corpus_reference, forme_originali, top_n=60, freq_minima=5):
    """Frequenza normalizzata per mille parole nel corpus target confrontata
    con quella nel corpus di riferimento: ratio = quante volte più frequente
    e' la parola nel target rispetto al riferimento."""
    freq_target = Counter(corpus_target)
    freq_reference = Counter(corpus_reference)
    tot_target = sum(freq_target.values())
    tot_reference = sum(freq_reference.values())
 
    risultati = []
    for radice in set(freq_target) | set(freq_reference):
        a = freq_target.get(radice, 0)
        c = freq_reference.get(radice, 0)
        if a + c < freq_minima:
            continue
        freq_norm_target = (a / tot_target) * 1000 if tot_target else 0
        freq_norm_reference = (c / tot_reference) * 1000 if tot_reference else 0
        ratio = freq_norm_target / (freq_norm_reference + 0.01)
 
        forma = forme_originali.get(radice, Counter()).most_common(1)
        forma_leggibile = forma[0][0] if forma else radice
 
        risultati.append({
            'parola': forma_leggibile,
            'freq_target': a,
            'freq_reference': c,
            'ratio': round(ratio, 2),
        })
 
    risultati.sort(key=lambda x: x['ratio'], reverse=True)
    return risultati[:top_n]
 
 
def stampa_keyness(risultati, titolo, n_stampati=15):
    print(f"\n--- {titolo} (top {n_stampati} mostrate, elenco completo nel CSV) ---")
    print(f"{'Parola':<20}{'Freq. target':<15}{'Freq. rif.':<15}{'Ratio':<10}")
    for r in risultati[:n_stampati]:
        print(f"{r['parola']:<20}{r['freq_target']:<15}{r['freq_reference']:<15}{r['ratio']:<10.2f}")
 
 
def esporta_per_categorizzazione(risultati, percorso_csv):
    """Salva i risultati con una colonna 'macrocategoria' vuota, pensata per
    essere aperta in Excel e compilata a mano durante la lettura: per ogni
    parola scrivi il nome della categoria a cui la assegni (o "escludi" se
    è un termine ambiguo/da non usare). Il CSV compilato diventa così la
    fonte dati diretta per l'analisi delle macrocategorie."""
    df_export = pd.DataFrame(risultati)
    df_export['macrocategoria'] = ''  # colonna da compilare manualmente
    df_export.to_csv(percorso_csv, index=False)
 
 
# =========================================================
# 3. KEYNESS GENERALE: TOSSICO (TUTTE LE ETICHETTE) vs ACCETTABILE
# =========================================================
corpus_accettabile, forme_accettabile = costruisci_corpus_stemmato(df_accettabile['text'])
corpus_tossico, forme_tossico = costruisci_corpus_stemmato(df_toxic['text'])
 
forme_unite = forme_tossico.copy()
for radice, contatore in forme_accettabile.items():
    forme_unite.setdefault(radice, Counter()).update(contatore)
 
risultati_generale = keyness_parole(corpus_tossico, corpus_accettabile, forme_unite, top_n=60)
esporta_per_categorizzazione(risultati_generale, "top60_parole_tossico_vs_accettabile.csv")
stampa_keyness(risultati_generale, "TOP 60 PAROLE: TOSSICO vs ACCETTABILE")
 
 
# =========================================================
# 4. STESSA ANALISI RIPETUTA PER SINGOLA ETICHETTA DI TOSSICITA'
# =========================================================
risultati_per_etichetta = {}
 
for etichetta in toxic_labels:
    testo_etichetta = df[df['hate_label_testo'] == etichetta]['text']
    corpus_etichetta, forme_etichetta = costruisci_corpus_stemmato(testo_etichetta)
 
    forme_unite_etichetta = forme_etichetta.copy()
    for radice, contatore in forme_accettabile.items():
        forme_unite_etichetta.setdefault(radice, Counter()).update(contatore)
 
    risultati = keyness_parole(corpus_etichetta, corpus_accettabile, forme_unite_etichetta, top_n=60)
    risultati_per_etichetta[etichetta] = risultati
 
    esporta_per_categorizzazione(risultati, f"top60_parole_{etichetta.lower()}.csv")
    stampa_keyness(risultati, f"TOP 60 PAROLE: {etichetta.upper()} vs ACCETTABILE")
 
print("\nTutti i file CSV sono stati esportati nella cartella corrente:")
print("- top60_parole_tossico_vs_accettabile.csv")
for etichetta in toxic_labels:
    print(f"- top60_parole_{etichetta.lower()}.csv")