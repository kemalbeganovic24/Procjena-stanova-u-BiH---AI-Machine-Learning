"""
Generiše SINTETIČKI (izmišljeni) dataset oglasa stanova u BiH za vježbu.

Podaci NISU stvarni oglasi. Cijene po m2 su okvirne i služe samo da
model ima šta da nauči. Dataset je namjerno "prljav" (različiti formati
cijena, nazivi gradova s greškama, prazna polja, duplikati, greške u
unosu), jer takvi izgledaju i pravi oglasi sa olx.ba.

Pokretanje:  python generisi_podatke.py
Rezultat:    data/stanovi_bih.csv
"""
import os
import numpy as np
import pandas as pd

SEED = 42
N = 1500
rng = np.random.default_rng(SEED)

# Okvirna osnovna cijena po m2 (KM) i "težina" grada (koliko oglasa ima)
GRADOVI = {
    "Sarajevo":   (3400, 0.30),
    "Banja Luka": (2500, 0.15),
    "Mostar":     (2300, 0.10),
    "Tuzla":      (2000, 0.10),
    "Zenica":     (1600, 0.09),
    "Bihać":      (1800, 0.07),
    "Travnik":    (1500, 0.06),
    "Vitez":      (1400, 0.05),
    "Bijeljina":  (1900, 0.08),
}

# Kako ljudi stvarno pišu nazive gradova u oglasima
VARIJANTE = {
    "Sarajevo":   ["Sarajevo", "sarajevo", "SARAJEVO", "Sarajevo "],
    "Banja Luka": ["Banja Luka", "Banjaluka", "banja luka"],
    "Mostar":     ["Mostar", "mostar"],
    "Tuzla":      ["Tuzla", "tuzla "],
    "Zenica":     ["Zenica", "zenica"],
    "Bihać":      ["Bihać", "Bihac"],
    "Travnik":    ["Travnik"],
    "Vitez":      ["Vitez", "vitez"],
    "Bijeljina":  ["Bijeljina", "bijeljina"],
}

STANJE_FAKTOR = {"Novogradnja": 1.25, "Renoviran": 1.08,
                 "Uobičajeno": 1.0, "Za renoviranje": 0.78}
GRIJANJE_FAKTOR = {"Centralno (gradsko)": 1.03, "Plin": 1.02,
                   "Struja": 0.97, "Čvrsto gorivo": 0.94}


def napravi_red():
    grad = rng.choice(list(GRADOVI), p=[v[1] for v in GRADOVI.values()])
    osnovna_m2 = GRADOVI[grad][0]

    sobe = int(rng.choice([1, 2, 3, 4, 5], p=[0.15, 0.35, 0.33, 0.13, 0.04]))
    kvadratura = round(float(np.clip(rng.normal(22 + sobe * 19, 9), 18, 200)), 1)

    stanje = rng.choice(list(STANJE_FAKTOR), p=[0.25, 0.2, 0.4, 0.15])
    if stanje == "Novogradnja":
        godina = int(rng.integers(2018, 2027))
    else:
        godina = int(rng.choice([rng.integers(1950, 1991), rng.integers(1991, 2018)],
                                p=[0.6, 0.4]))

    sprat_broj = int(rng.integers(-1, 12))
    lift = bool(sprat_broj >= 4 or (godina > 2005 and rng.random() < 0.7))
    parking = bool(rng.random() < (0.65 if godina > 2010 else 0.3))
    balkon = bool(rng.random() < 0.7)
    grijanje = rng.choice(list(GRIJANJE_FAKTOR), p=[0.45, 0.15, 0.25, 0.15])

    # "Prava" cijena po pravilima + šum (kao razlika u pregovaranju, lokaciji...)
    m2 = osnovna_m2 * STANJE_FAKTOR[stanje] * GRIJANJE_FAKTOR[grijanje]
    m2 *= 1 + max(0, godina - 1990) * 0.004
    m2 *= 1.04 if parking else 1.0
    m2 *= 1.03 if lift else (0.96 if sprat_broj >= 4 else 1.0)
    m2 *= 1.02 if balkon else 1.0
    m2 *= 0.9 if sprat_broj <= 0 else 1.0
    m2 *= 1 - max(0, kvadratura - 90) * 0.002  # veliki stanovi jeftiniji po m2
    cijena = kvadratura * m2 * rng.lognormal(0, 0.12)
    cijena = int(round(cijena, -3))

    return dict(
        grad=grad, kvadratura=kvadratura, broj_soba=sobe, sprat=sprat_broj,
        godina_izgradnje=godina, lift=lift, parking=parking, balkon=balkon,
        stanje=stanje, grijanje=grijanje, cijena_km=cijena,
    )


def zaprljaj(df):
    """Pretvara uredne podatke u ono kako izgledaju stvarni oglasi."""
    df = df.copy()

    # Gradovi u raznim varijantama
    df["grad"] = [rng.choice(VARIJANTE[g]) for g in df["grad"]]

    # Sprat kao tekst
    def sprat_tekst(s):
        if s == -1:
            return "Suteren"
        if s == 0:
            return rng.choice(["Prizemlje", "prizemlje", "0"])
        return rng.choice([str(s), f"{s}. sprat"], p=[0.7, 0.3])
    df["sprat"] = df["sprat"].apply(sprat_tekst)

    # Da/Ne umjesto True/False, ponekad nedostaje
    for kol in ["lift", "parking", "balkon"]:
        df[kol] = df[kol].map({True: "Da", False: "Ne"})
        df.loc[rng.random(len(df)) < 0.06, kol] = np.nan

    # Cijena u raznim formatima
    def cijena_tekst(c):
        r = rng.random()
        if r < 0.45:
            return str(c)
        if r < 0.75:
            return f"{c:,}".replace(",", ".") + " KM"
        if r < 0.9:
            return f"{c:,} KM".replace(",", ".")
        return f"{c} KM"
    df["cijena_km"] = df["cijena_km"].apply(cijena_tekst)
    df.loc[rng.random(len(df)) < 0.04, "cijena_km"] = "Po dogovoru"

    # Nedostajuće vrijednosti
    df.loc[rng.random(len(df)) < 0.05, "kvadratura"] = np.nan
    df.loc[rng.random(len(df)) < 0.08, "godina_izgradnje"] = np.nan
    df.loc[rng.random(len(df)) < 0.07, "grijanje"] = np.nan

    # Greške u unosu (outlieri)
    idx = rng.choice(len(df), 6, replace=False)
    df.loc[idx[:3], "kvadratura"] = df.loc[idx[:3], "kvadratura"] * 10   # 65 -> 650
    df.loc[idx[3:], "cijena_km"] = ["1", "1000", "999999999"]            # "1 KM" oglasi

    # Duplikati (isti oglas objavljen dvaput)
    dup = df.sample(40, random_state=SEED)
    df = pd.concat([df, dup], ignore_index=True)

    # Kolona id oglasa, pa promiješaj redove
    df = df.sample(frac=1, random_state=SEED).reset_index(drop=True)
    df.insert(0, "id_oglasa", rng.integers(10_000_000, 99_999_999, len(df)))
    df.loc[df.duplicated(subset=df.columns[1:]), "id_oglasa"] = rng.integers(
        10_000_000, 99_999_999, df.duplicated(subset=df.columns[1:]).sum())
    return df


if __name__ == "__main__":
    cisto = pd.DataFrame([napravi_red() for _ in range(N)])
    prljavo = zaprljaj(cisto)
    os.makedirs("data", exist_ok=True)
    prljavo.to_csv("data/stanovi_bih.csv", index=False)
    print(f"Sačuvano {len(prljavo)} oglasa u data/stanovi_bih.csv")
