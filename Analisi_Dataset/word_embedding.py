from pathlib import Path
import pandas as pd
import numpy as np
import nltk
from nltk.tokenize import word_tokenize
from gensim.models import FastText
from scipy.spatial.distance import cosine
import matplotlib.pyplot as plt
from sklearn.manifold import TSNE
from matplotlib.lines import Line2D

percorso_dataset = Path(r"C:\Users\mikyv\Desktop\tesi-infouma\YouTube\Dataset_Unito_Analizzato.parquet")
df = pd.read_parquet(percorso_dataset)

mappa_etichette = {
    "LABEL_0": "Accettabile",
    "LABEL_1": "Inappropriato",
    "LABEL_2": "Offensivo",
    "LABEL_3": "Violento",
}
df['hate_label_testo'] = df['hate_label'].map(mappa_etichette)

etichette_tossiche = ["Inappropriato", "Offensivo", "Violento"]
df_toxic = df[df['hate_label_testo'].isin(etichette_tossiche)].copy()

testi_tossici = df_toxic['text'].astype(str).tolist()
testo_tokenizzato = [word_tokenize(t.lower(), language='italian') for t in testi_tossici]

ft_model = FastText(sentences=testo_tokenizzato, vector_size=100, window=5, min_count=2, workers=4)


dizionario_categorie = {
    "Turpiloquio_intensificativo": ["cazzo", "merda","minchia","cagare","caz","caxxo","porca","palle","fanculo","minkia","sticazzi","cacare","sega","fuck","shit","stracazzo","vaffanculo","vaff","cazzoooo","cazzooo","cax","cazzooooo","miseria","sfaccim","cazzzo","cazzoo","caghi","incazzato","pisciare","cagher","cagali","seghe","cacarella"],
    "Insulti_denigratori_capacità": ["stronzate", "coglioni","fottuto","cazzaro","pagliacci","buffone","pirla","dementi","cojoni","cazzone","infame","bastardo","idioti","incompetenti","rincoglioniti","cialtroni","poveraccio","patetico","imbecilli","truffatori","ciarlatano","scemo","deficiente","arrogante","gentaglia","viscido","capra","rosiconi","patacca","poraccio","bugiardo","psicopatico","pappone","frustrati","paraculo","cretino","ipocrita","ridicolo","asino","bulletto","ingrato","babbeo","stronzo","merdoso","minchioni"],
    "Insulti_sessuali_sessisti": ["culo","puttana","troia","fregna","vacca","inculato","inculati","putt"],
    "Disprezzo_esclamativo": ["schifo"],
    "Insulti_estetici_corporei": ["panzone","nano","inguardabile","schifoso"],
    "Imprecazioni_espressioni_blasfeme": ["bestemmione","fottutissimo","porcodio","mortacci","diocane","porcatroia","porcoddio"],
    "Accuse_doping": ["bombe","bombette","dopatissimo"],
    "Minacce_violenza_fisica": ["sberle","fucile","schiaffi","randellate","badile","cazzottone","mitragliatrice","pistola","montante","schiaffone","spranga","cazzotto","semiautomatico"]
}

centroidi = {}
print("\nCalcolo dei centroidi semantici...")
for categoria, parole in dizionario_categorie.items():
    vettori_categoria = []
    for p in parole:
        if p in ft_model.wv:
            vettori_categoria.append(ft_model.wv[p])
    
    if vettori_categoria:
        centroidi[categoria] = np.mean(vettori_categoria, axis=0)
        print(f" - Centroide per '{categoria}' creato con {len(vettori_categoria)} parole valide.")
    else:
        print(f" - ATTENZIONE: Nessuna parola valida trovata per '{categoria}'.")

# 5. MOTORE DI CLASSIFICAZIONE
def classifica_parola(parola, model, centroidi, soglia=0.6):
    if parola not in model.wv:
        return None, 0.0
    
    vec_parola = model.wv[parola]
    miglior_categoria = None
    miglior_sim = -1
    
    for categoria, centroide in centroidi.items():
        sim = 1 - cosine(vec_parola, centroide)
        if sim > miglior_sim:
            miglior_sim = sim
            miglior_categoria = categoria
            
    if miglior_sim >= soglia:
        return miglior_categoria, miglior_sim
    return None, 0.0

def annota_commento(testo, model, centroidi, soglia=0.6):
    tokens = word_tokenize(str(testo).lower(), language='italian')
    categorie_trovate = {}
    
    for t in tokens:
        cat, sim = classifica_parola(t, model, centroidi, soglia)
        if cat:
            if cat not in categorie_trovate or sim > categorie_trovate[cat]:
                categorie_trovate[cat] = sim
                
    if categorie_trovate:
        return max(categorie_trovate, key=categorie_trovate.get)
    else:
        return "Non Classificato"

# 6. ESECUZIONE E RISULTATI
soglia_test = 0.6
print(f"\nAnnotazione automatica dei {len(df_toxic)} commenti tossici (Soglia: {soglia_test})...")
df_toxic['label_fasttext'] = df_toxic['text'].apply(lambda x: annota_commento(x, ft_model, centroidi, soglia=soglia_test))

print("\n--- RISULTATO DELLA CLASSIFICAZIONE SEMANTICA ---")
print(df_toxic['label_fasttext'].value_counts())
print("-" * 49)

# GENERAZIONE DEL GRAFICO CON PAROLE SCOPERTE

print("\nEstrazione delle parole più vicine ai centroidi nello spazio vettoriale...")

parole_da_plottare = []
vettori_da_plottare = []
colori_punti = []
etichette_punti = []

# Mappa di colori
colori_disponibili = ['#d62728', '#1f77b4', '#ff7f0e', '#2ca02c', '#9467bd', '#8c564b', '#e377c2', '#7f7f7f']
mappa_colori = {cat: colori_disponibili[i % len(colori_disponibili)] for i, cat in enumerate(dizionario_categorie.keys())}

# 1. Inseriamo le parole manuali del dizionario
for categoria, parole in dizionario_categorie.items():
    for p in parole:
        if p in ft_model.wv:
            parole_da_plottare.append(p)
            vettori_da_plottare.append(ft_model.wv[p])
            colori_punti.append(mappa_colori[categoria])
            etichette_punti.append("parola_dizionario")
            
    # 2. Troviamo anche le 5 parole PIÙ VICINE al centroide che il modello ha "scoperto"
    if categoria in centroidi:
        simili = ft_model.wv.similar_by_vector(centroidi[categoria], topn=5)
        for parola_simile, sim_score in simili:
            # Evitiamo di inserire parole già presenti manualmente
            if parola_simile not in parole_da_plottare:
                parole_da_plottare.append(f"+{parola_simile}") 
                vettori_da_plottare.append(ft_model.wv[parola_simile])
                colori_punti.append(mappa_colori[categoria])
                etichette_punti.append("parola_scoperta")

    # 3. Aggiungiamo il centroide
    if categoria in centroidi:
        parole_da_plottare.append(categoria)
        vettori_da_plottare.append(centroidi[categoria])
        colori_punti.append('black')
        etichette_punti.append("centroide")

X = np.array(vettori_da_plottare)

# Riduzione dimensionale con t-SNE
tsne = TSNE(n_components=2, random_state=42, perplexity=15, init='pca')
risultato_2d = tsne.fit_transform(X)

# Creazione del grafico
plt.figure(figsize=(14, 11))
for i in range(len(parole_da_plottare)):
    x_coord = risultato_2d[i, 0]
    y_coord = risultato_2d[i, 1]
    elemento = parole_da_plottare[i]
    colore = colori_punti[i]
    tipo = etichette_punti[i]
    
    if tipo == "centroide":
        plt.scatter(x_coord, y_coord, c=colore, marker='X', s=500, edgecolor='black', zorder=5)
        
        # MIGLIORAMENTO 1: Tolgo gli underscore dai nomi delle categorie e li metto in maiuscolo
        nome_pulito = elemento.replace('_', ' ').upper()
        
        plt.annotate(f"★ {nome_pulito}", (x_coord, y_coord), 
                     xytext=(0, 16), textcoords='offset points', 
                     ha='center', fontweight='bold', fontsize=16, zorder=6,
                     bbox=dict(boxstyle="round,pad=0.3", fc="white", ec="black", alpha=0.9))
                     
    elif tipo == "parola_scoperta":
        # MIGLIORAMENTO 2: Contorno scuro ai quadratini per renderli più visibili sul fondo bianco
        plt.scatter(x_coord, y_coord, c=colore, alpha=0.6, s=70, marker='s', edgecolor='dimgrey')
        plt.annotate(elemento, (x_coord, y_coord), 
                     xytext=(3, 3), textcoords='offset points', 
                     fontsize=14, alpha=0.8, fontstyle='italic')
                     
    else:
        plt.scatter(x_coord, y_coord, c=colore, alpha=0.8, s=100, edgecolor='white')
        plt.annotate(elemento, (x_coord, y_coord), 
                     xytext=(4, 4), textcoords='offset points', 
                     fontsize=14, alpha=0.9, fontweight='semibold')

# MIGLIORAMENTO 3: Aggiunta di una piccola legenda esplicativa
elementi_legenda = [
    Line2D([0], [0], marker='X', color='w', label='Centroide Categoria', markerfacecolor='grey', markersize=14, markeredgecolor='black'),
    Line2D([0], [0], marker='o', color='w', label='Parola Dizionario', markerfacecolor='grey', markersize=12),
    Line2D([0], [0], marker='s', color='w', label='Parola Scoperta (FastText)', markerfacecolor='grey', markersize=11)
]
plt.legend(handles=elementi_legenda, loc='lower right', fontsize=12, title="Tipologia Termini", title_fontsize=16, framealpha=0.9)

plt.title("Spazio Semantico Esteso: Ancore Manuali e Termini Scoperti da FastText (t-SNE)", fontsize=22, fontweight='bold', pad=25)
plt.xlabel("Dimensione t-SNE 1", fontsize=16)
plt.ylabel("Dimensione t-SNE 2", fontsize=16)
plt.grid(True, linestyle='--', alpha=0.3)

plt.tight_layout()
plt.savefig('spazio_semantico_esteso.png', dpi=300, bbox_inches='tight')
print("\nGrafico esteso salvato con successo come 'spazio_semantico_esteso.png'!")
plt.show()