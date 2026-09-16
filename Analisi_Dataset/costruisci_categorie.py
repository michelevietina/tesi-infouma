

import pandas as pd

# Elenca qui i CSV compilati che vuoi usare come fonte per le categorie.
# Puoi includerne quanti ne vuoi: le parole vengono unite ed eventuali
# duplicati (es. "cazzo" presente in più file) vengono contati una volta sola.
percorsi_csv = [
    "top60_parole_tossico_vs_accettabile.csv",
    "top60_parole_inappropriato.csv",
    "top60_parole_offensivo.csv",
    "top60_parole_violento.csv",
]

# Valori nella colonna 'macrocategoria' da ignorare (celle vuote o marcate
# esplicitamente come da escludere)
VALORI_DA_IGNORARE = {'', 'escludi', 'exclude', 'nan'}


def costruisci_categorie_da_csv(percorsi_csv):
    categorie = {}  # categoria -> set di parole (per evitare duplicati)

    for percorso in percorsi_csv:
        try:
            df_csv = pd.read_csv(percorso)
        except FileNotFoundError:
            print(f"ATTENZIONE: file non trovato, salto: {percorso}")
            continue

        if 'macrocategoria' not in df_csv.columns or 'parola' not in df_csv.columns:
            print(f"ATTENZIONE: {percorso} non ha le colonne attese (parola, macrocategoria), salto")
            continue

        for _, riga in df_csv.iterrows():
            categoria = str(riga['macrocategoria']).strip()
            if categoria.lower() in VALORI_DA_IGNORARE:
                continue
            parola = str(riga['parola']).strip().lower()
            categorie.setdefault(categoria, set()).add(parola)

    # Converte i set in liste ordinate, per un output leggibile e riproducibile
    return {categoria: sorted(parole) for categoria, parole in categorie.items()}


def stampa_come_dizionario_python(categorie):
    print("categorie_grezze = {")
    for categoria, parole in categorie.items():
        parole_formattate = ", ".join(f"'{p}'" for p in parole)
        print(f"    '{categoria}': [{parole_formattate}],")
    print("}")


if __name__ == "__main__":
    categorie = costruisci_categorie_da_csv(percorsi_csv)

    if not categorie:
        print("\nNessuna categoria trovata. Controlla che:")
        print("- i percorsi dei CSV siano corretti")
        print("- la colonna 'macrocategoria' sia stata compilata per almeno qualche riga")
    else:
        print(f"\nTrovate {len(categorie)} categorie, per un totale di "
              f"{sum(len(v) for v in categorie.values())} parole uniche.\n")
        for categoria, parole in categorie.items():
            print(f"- {categoria}: {len(parole)} parole")

        print("\n--- Copia il blocco qui sotto al posto di 'categorie_grezze' nello script principale ---\n")
        stampa_come_dizionario_python(categorie)