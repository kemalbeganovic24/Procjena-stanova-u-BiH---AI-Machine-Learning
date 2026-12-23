"""
Pretvara tekst kopiran sa olx.ba (PIK) stranice rezultata u CSV.

KAKO SKUPITI PODATKE:
  1. Otvori https://olx.ba/pretraga?category_id=23 (Stanovi i apartmani)
  2. Filteri: Lokacija = jedan grad, Vrsta oglasa = Prodaja
  3. Klikni bilo gdje na stranicu -> Ctrl+A -> Ctrl+C
  4. Zalijepi u fajl sirovi/<Grad>.txt  (npr. sirovi/Vitez.txt)
     Za sljedeću stranicu rezultata samo zalijepi ispod u isti fajl
     ili napravi sirovi/Vitez_2.txt. Sve iza "_" se ignoriše.
  5. Ponovi za druge gradove, pa pokreni:

       python prikupi_oglase.py

  Rezultat: data/stanovi_olx.csv

Skripta preskače oglase za iznajmljivanje, oglase bez cijene ("Na upit")
i duplikate. Kod akcijskih cijena uzima akcijsku (trenutnu) cijenu.
"""
import csv
import glob
import os
import re
import sys
from datetime import date

RE_FOTO = re.compile(r"^Fotografija \d+ od \d+$")
RE_KVADRATURA = re.compile(r"^([\d.,]+)\s*(㎡|m2|m²)$")
RE_SOBE = re.compile(r"\((\d+(?:[.,]\d)?)\)\s*$")
RE_CIJENA = re.compile(r"^([\d.]+)\s*KM$")
RE_VRIJEME = re.compile(r"^prije \d+")

KOLONE = ["grad", "regija", "naslov", "kvadratura", "broj_soba", "novogradnja",
          "cijena_km", "datum_prikupljanja"]


def u_broj(tekst):
    return float(tekst.replace(",", "."))


def parsiraj_tekst(tekst, grad):
    """Vraća listu oglasa (dict) iz teksta jedne ili više stranica rezultata."""
    linije = [l.strip() for l in tekst.splitlines() if l.strip()]

    # Svaki oglas počinje linijom "Fotografija 1 od N", a naslov je odmah ispod
    pocetci = [i for i, l in enumerate(linije) if RE_FOTO.match(l)]
    oglasi = []
    for n, start in enumerate(pocetci):
        kraj = pocetci[n + 1] if n + 1 < len(pocetci) else len(linije)
        blok = linije[start + 1:kraj]
        if not blok:
            continue

        oglas = {"grad": grad, "naslov": blok[0], "kvadratura": None,
                 "broj_soba": None, "novogradnja": 0, "cijena_km": None,
                 "iznajmljivanje": False}
        for l in blok[1:]:
            if m := RE_KVADRATURA.match(l):
                oglas["kvadratura"] = u_broj(m.group(1))
            elif "soban" in l.lower() and (m := RE_SOBE.search(l)):
                oglas["broj_soba"] = u_broj(m.group(1))
            elif l == "Novogradnja":
                oglas["novogradnja"] = 1
            elif l == "Iznajmljivanje":
                oglas["iznajmljivanje"] = True
            elif m := RE_CIJENA.match(l):
                # Ako postoji akcijska cijena, ona dolazi poslije i prepiše staru
                oglas["cijena_km"] = int(m.group(1).replace(".", ""))
            elif l == "Na upit":
                oglas["cijena_km"] = None
        oglasi.append(oglas)
    return oglasi


def grad_iz_naziva(putanja):
    ime = os.path.splitext(os.path.basename(putanja))[0]
    return ime.split("_")[0].replace("-", " ").strip().title()


def main(folder="sirovi", izlaz="data/stanovi_olx.csv"):
    # Traži .txt i u podfolderima (npr. sirovi/ZDK/Zenica_1.txt)
    fajlovi = sorted(glob.glob(os.path.join(folder, "**", "*.txt"), recursive=True))
    if not fajlovi:
        sys.exit(f"Nema .txt fajlova u folderu '{folder}/'. Pogledaj upute na vrhu skripte.")

    svi, vidjeni = [], set()
    statistika = {"ukupno": 0, "iznajmljivanje": 0, "bez_cijene": 0,
                  "nepotpuno": 0, "duplikat": 0}
    danas = date.today().isoformat()

    for putanja in fajlovi:
        grad = grad_iz_naziva(putanja)
        # Regija/kanton = naziv podfoldera (prazno ako je fajl direktno u sirovi/)
        roditelj = os.path.basename(os.path.dirname(putanja))
        regija = "" if os.path.abspath(os.path.dirname(putanja)) == os.path.abspath(folder) else roditelj
        with open(putanja, encoding="utf-8") as f:
            oglasi = parsiraj_tekst(f.read(), grad)
        print(f"{putanja}: {len(oglasi)} oglasa pronađeno ({grad})")

        for o in oglasi:
            statistika["ukupno"] += 1
            if o["iznajmljivanje"]:
                statistika["iznajmljivanje"] += 1
                continue
            if o["cijena_km"] is None:
                statistika["bez_cijene"] += 1
                continue
            if o["kvadratura"] is None or o["broj_soba"] is None:
                statistika["nepotpuno"] += 1
                continue
            kljuc = (o["grad"], o["naslov"], o["kvadratura"], o["cijena_km"])
            if kljuc in vidjeni:
                statistika["duplikat"] += 1
                continue
            vidjeni.add(kljuc)
            o["datum_prikupljanja"] = danas
            o["regija"] = regija
            svi.append({k: o[k] for k in KOLONE})

    # Dodaj na postojeći CSV (da možeš skupljati više dana), bez duplikata
    postojeci = []
    if os.path.exists(izlaz):
        with open(izlaz, encoding="utf-8") as f:
            postojeci = list(csv.DictReader(f))
        stari_kljucevi = {(r["grad"], r["naslov"], float(r["kvadratura"]), int(r["cijena_km"]))
                          for r in postojeci}
        novi = [r for r in svi if (r["grad"], r["naslov"], r["kvadratura"], r["cijena_km"])
                not in stari_kljucevi]
        statistika["duplikat"] += len(svi) - len(novi)
        svi = novi

    os.makedirs(os.path.dirname(izlaz), exist_ok=True)
    with open(izlaz, "w", newline="", encoding="utf-8") as f:
        pisac = csv.DictWriter(f, fieldnames=KOLONE)
        pisac.writeheader()
        pisac.writerows(postojeci + svi)

    print("\nPreskočeno:",
          f"{statistika['iznajmljivanje']} iznajmljivanje,",
          f"{statistika['bez_cijene']} bez cijene,",
          f"{statistika['nepotpuno']} nepotpuno,",
          f"{statistika['duplikat']} duplikata")
    print(f"Dodano {len(svi)} novih oglasa. Ukupno u {izlaz}: {len(postojeci) + len(svi)}")


if __name__ == "__main__":
    main()
