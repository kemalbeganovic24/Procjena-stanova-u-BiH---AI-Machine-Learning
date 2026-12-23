"""
Pretvara tekst kopiran sa gohome.ba (lista stanova) u CSV.

KAKO SKUPITI PODATKE:
  1. Otvori https://www.gohome.ba/nekretnine/<grad>/stan  (npr. .../zenica/stan)
  2. Cmd+A -> Cmd+C
  3. Zalijepi u sirovi_gohome/<Regija>/<Grad>.txt  (npr. sirovi_gohome/ZDK/Zenica_1.txt)
     Druga stranica rezultata: Zenica_2.txt
     Za naselje: sirovi_gohome/KS/Sarajevo (Grbavica).txt
  4. Pokreni:  python3 prikupi_gohome.py

  Rezultat: data/stanovi_gohome.csv

Skripta uzima samo oglase tipa "Stan". Iz opisa izvlači broj soba, sprat i
opremu (lift, parking, garaža, balkon...). Sumnjive oglase (kuće, vikendice,
zamjene) ne izbacuje, nego ih označi u koloni 'sumnjivo', pa ih notebook može
pregledati i izbaciti.
"""
import csv
import glob
import os
import re
import sys
import unicodedata
from datetime import date

# "Stan, ZENICA, Mokušnice, 219.000 KM, 59,00 m2"  (naselje nije uvijek tu)
RE_ZAGLAVLJE = re.compile(
    r"^(?P<vrsta>Stan|Apartman|Kuća|Zemljište|Poslovni prostor|Garaža|Vikendica|Farma|Hotel),\s*"
    r"(?P<grad>[^,]+?),\s*(?:(?P<naselje>[^,]+?),\s*)?"
    r"(?P<cijena>[\d.]+)\s*KM,\s*(?P<kvadratura>[\d.,]+)\s*m2\s*$")
RE_DATUM = re.compile(r"^(\d{2})\.(\d{2})\.(\d{4})\.,?$")
RE_IZVOR = re.compile(r"^(www\.\S+|https?://\S+)$")
KRAJ_LISTE = ("Prikazane nekretnine", "zelena zona", "Stanovi ", "Česti upiti")

KOLONE = ["grad", "naselje", "regija", "kvadratura", "broj_soba", "sprat", "cijena_km",
          "lift", "parking", "garaza", "balkon", "centralno_grijanje", "namjesten",
          "adaptiran", "novogradnja", "sumnjivo", "datum_oglasa", "izvor", "opis",
          "datum_prikupljanja"]


def bez_nasih(t):
    return unicodedata.normalize("NFKD", t.replace("đ", "dj").replace("Đ", "Dj")).encode("ascii", "ignore").decode().lower()


SOBE = [  # redoslijed je bitan: "dvoiposoban" prije "dvosoban"
    (r"garsonjer|jednosoban|1\.?\s*soban", 1), (r"jednoiposoban", 1.5),
    (r"dvoiposoban", 2.5), (r"dvosoban|dvosobn|2\.?\s*soban", 2),
    (r"troiposoban", 3.5), (r"trosoban|trosobn|3\.?\s*soban", 3),
    (r"cetverosoban|cetverosobn|4\.?\s*soban", 4), (r"petosoban|5\.?\s*soban", 5),
]
REDNI = {"prvom": 1, "drugom": 2, "trecem": 3, "cetvrtom": 4, "petom": 5, "sestom": 6,
         "sedmom": 7, "osmom": 8, "devetom": 9, "desetom": 10}


def broj_soba(opis):
    """Uzima PRVI spomenuti broj soba (kasnije se često spominje stan za zamjenu)."""
    t = bez_nasih(opis)
    nadjeni = []
    for uzorak, broj in SOBE:
        m = re.search(uzorak, t)
        if m:
            nadjeni.append((m.start(), -len(m.group(0)), broj))
    return min(nadjeni)[2] if nadjeni else ""


def sprat(opis):
    t = bez_nasih(opis)
    if re.search(r"\bu prizemlju|\bprizemni stan|\bstan u prizemlju|\bsuterenski stan", t):
        return 0
    m = re.search(r"\b(\d{1,2})\s*\.?\s*(sprat|kat|etaz)", t) or re.search(r"\bsprat\s*:?\s*(\d{1,2})\b", t)
    if m:
        return int(m.group(1))
    m = re.search(r"\b(" + "|".join(REDNI) + r")\s+(spratu|katu)", t)
    return REDNI[m.group(1)] if m else ""


def oprema(opis):
    t = bez_nasih(opis)
    posjeduje = t.split("nekretnina posjeduje", 1)[1] if "nekretnina posjeduje" in t else ""
    sve = t  # i slobodan tekst ("ima lift", "renoviran")
    return {
        "lift": int(" lift" in " " + posjeduje or bool(re.search(r"\blift", sve))),
        "parking": int("parking" in sve),
        "garaza": int(bool(re.search(r"garaz", sve))),
        "balkon": int(bool(re.search(r"balkon|lodj|terasa", sve))),
        "centralno_grijanje": int("centralno grijanje" in sve),
        "namjesten": int(bool(re.search(r"namjesten|opremljen", sve))),
        "adaptiran": int(bool(re.search(r"adaptiran|renovir", sve))),
        "novogradnja": int(bool(re.search(r"novogradnj|novoizgradjen|u izgradnji", sve))),
    }


def sumnjivo(opis):
    """Oglasi označeni kao 'Stan' koji to vjerovatno nisu."""
    t = bez_nasih(opis)
    razlozi = []
    if re.search(r"\bkuc[aeiu]\b|vikendic|imanje|okucnic|parcel|placa? ", t):
        razlozi.append("kuca/zemljiste")
    if "mijenjam" in t and "ne prodaje" in t:
        razlozi.append("samo zamjena")
    if re.search(r"\bnajam\b|iznajmljuje|izdaje se", t):
        razlozi.append("najam")
    if re.search(r"\bneum\b|jadransk|\bna moru\b", t):
        razlozi.append("druga lokacija")
    return ";".join(razlozi)


def parsiraj(tekst, grad_fajla, regija):
    linije = [l.strip() for l in tekst.splitlines()]
    oglasi, i = [], 0
    while i < len(linije):
        m = RE_ZAGLAVLJE.match(linije[i])
        if not m:
            i += 1
            continue
        o = {"vrsta": m["vrsta"], "grad": m["grad"].strip().title() or grad_fajla,
             "naselje": (m["naselje"] or "").strip(), "regija": regija,
             "cijena_km": int(m["cijena"].replace(".", "")),
             "kvadratura": float(m["kvadratura"].replace(".", "").replace(",", ".")),
             "datum_oglasa": "", "izvor": ""}
        opis = []
        i += 1
        while i < len(linije) and not RE_ZAGLAVLJE.match(linije[i]):
            l = linije[i]
            if l.startswith(KRAJ_LISTE):
                break
            if d := RE_DATUM.match(l):
                o["datum_oglasa"] = f"{d[3]}-{d[2]}-{d[1]}"
            elif RE_IZVOR.match(l) and not o["izvor"]:
                o["izvor"] = l
            elif l and not l.startswith("cca ") and l != "Kretanje cijena nekretnine":
                opis.append(l)
            i += 1
        o["opis"] = " ".join(opis)
        oglasi.append(o)
    return oglasi


def main(folder="sirovi_gohome", izlaz="data/stanovi_gohome.csv"):
    fajlovi = sorted(glob.glob(os.path.join(folder, "**", "*.txt"), recursive=True))
    if not fajlovi:
        sys.exit(f"Nema .txt fajlova u '{folder}/'. Pogledaj upute na vrhu skripte.")

    redovi, vidjeni = [], {}
    stat = {"ukupno": 0, "nije_stan": 0, "duplikat": 0}
    for putanja in fajlovi:
        ime = os.path.splitext(os.path.basename(putanja))[0].split("_")[0].strip()
        m = re.match(r"^(.*?)\s*\((.*?)\)\s*$", ime)          # "Sarajevo (Grbavica)"
        grad_fajla, naselje_fajla = (m.group(1).strip(), m.group(2).strip()) if m else (ime, "")
        roditelj = os.path.dirname(putanja)
        regija = "" if os.path.abspath(roditelj) == os.path.abspath(folder) else os.path.basename(roditelj)
        with open(putanja, encoding="utf-8") as f:
            oglasi = parsiraj(f.read(), grad_fajla, regija)
        print(f"{putanja}: {len(oglasi)} oglasa pronađeno" + (f" (naselje: {naselje_fajla})" if naselje_fajla else ""))

        for o in oglasi:
            stat["ukupno"] += 1
            if o["vrsta"] != "Stan":
                stat["nije_stan"] += 1
                continue
            if naselje_fajla:   # naselje i grad iz imena fajla imaju prednost
                o["naselje"] = naselje_fajla
                o["grad"] = grad_fajla.title()
            kljuc = (o["grad"], o["cijena_km"], o["kvadratura"], bez_nasih(o["opis"])[:80])
            if kljuc in vidjeni:
                stat["duplikat"] += 1
                if naselje_fajla:   # isti oglas već viđen u fajlu grada: dopiši mu naselje
                    redovi[vidjeni[kljuc]]["naselje"] = naselje_fajla
                continue
            vidjeni[kljuc] = len(redovi)
            o.update(oprema(o["opis"]))
            o["broj_soba"] = broj_soba(o["opis"])
            o["sprat"] = sprat(o["opis"])
            o["sumnjivo"] = sumnjivo(o["opis"])
            o["opis"] = o["opis"][:300]
            o["datum_prikupljanja"] = date.today().isoformat()
            redovi.append({k: o[k] for k in KOLONE})

    os.makedirs(os.path.dirname(izlaz), exist_ok=True)
    with open(izlaz, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=KOLONE)
        w.writeheader()
        w.writerows(redovi)

    godine = {}
    for r in redovi:
        g = r["datum_oglasa"][:4] or "?"
        godine[g] = godine.get(g, 0) + 1
    print(f"\nPreskočeno: {stat['nije_stan']} nisu stanovi, {stat['duplikat']} duplikata")
    print(f"Sumnjivih (kuće, zamjene...): {sum(1 for r in redovi if r['sumnjivo'])}")
    print("Oglasa po godini objave:", dict(sorted(godine.items())))
    nas = {}
    for r in redovi:
        if r["naselje"]:
            nas[(r["grad"], r["naselje"])] = nas.get((r["grad"], r["naselje"]), 0) + 1
    vazna = sorted(((g, n, c) for (g, n), c in nas.items() if c >= 5), key=lambda x: -x[2])
    print("Naselja sa 5+ oglasa:", ", ".join(f"{g}-{n} ({c})" for g, n, c in vazna[:25]))
    print(f"Sačuvano {len(redovi)} stanova u {izlaz}")


if __name__ == "__main__":
    main()
