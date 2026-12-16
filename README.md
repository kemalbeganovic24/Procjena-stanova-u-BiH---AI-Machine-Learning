# Procjena cijena stanova u BiH: Machine Learning

Model mašinskog učenja koji procjenjuje cijenu stana u KM na osnovu grada, regije, kvadrature, broja soba i ključnih riječi iz naslova oglasa. Treniran je na **stvarnim oglasima sa olx.ba** prikupljenim iz cijele Bosne i Hercegovine.

**Probaj aplikaciju:** [procjena-stanova.streamlit.app](https://procjena-stanova.streamlit.app) <!-- zamijeni pravim linkom nakon objave -->

![Cijene po regijama](images/cijene_po_regiji.png)

## Ukratko

| | |
|---|---|
| **Podaci** | 619 oglasa nakon čišćenja, 74 grada, 16 kantona/regija (FBiH, RS, Brčko distrikt) |
| **Najbolji model** | Ridge regresija nad logaritmom cijene |
| **Tipična greška** | 12,8% (medijan, 5-fold cross-validation) |
| **R²** | 0,65 |

## Rezultati

Svi modeli su ocijenjeni **5-fold cross-validationom**: svaki oglas je jednom bio u testnom skupu.

| Model | MAE (KM) | R² |
|---|---|---|
| Baseline (prosječna cijena) | 94.161 | −0,02 |
| **Ridge regresija (log)** | **45.116** | **0,65** |
| Random Forest (log) | 48.078 | 0,64 |
| Gradient Boosting (log) | 48.298 | 0,65 |

- Za **polovinu stanova** model promaši za manje od 13%, a za **65%** stanova za manje od 20%.
- Jednostavna Ridge regresija je jednako dobra kao složeniji modeli (Random Forest, Gradient Boosting), jer na ~600 oglasa stabla nemaju dovoljno podataka da pokažu prednost.

### Analiza grešaka

![Analiza grešaka](images/analiza_gresaka.png)

Model najviše griješi kod:
- **stanova u selima i devastiranih stanova** (npr. Vareš Majdan, Miljevina), koji su mnogo jeftiniji od prosjeka grada
- **luksuznih stanova** (penthouse, Roof Gardens Trebević), jer naslov ne opisuje koliko su ekskluzivni
- **pogrešno unesenih podataka** u oglasu (npr. naslov kaže 61 m², a oglas 29 m²)
- **kantona s vrlo malo oglasa** (K10, PK, BPK imaju po 2–4 oglasa), gdje model nema iz čega učiti

### Šta utiče na cijenu

![Uticaj osobina i regija](images/uticaj_osobina.png)

Kod istog grada i kvadrature, oglasi s riječima *garaža/parking*, *namješten* i *luksuz* u naslovu su 10–20% skuplji. Najskuplje regije su Kanton Sarajevo i Hercegovačko-neretvanski kanton.

## Šta projekat pokazuje

- **Prikupljanje podataka:** vlastita Python skripta (`prikupi_oglase.py`) pretvara tekst stranice olx.ba u CSV, a regiju uzima iz strukture foldera
- **Čišćenje podataka:** spajanje različitih naziva istog grada (`Brcko` / `Brčko`), uklanjanje 184 duplikata, grešaka u cijenama i oglasa iz inostranstva
- **Feature engineering:** regija i entitet, ključne riječi iz naslova (novogradnja, renoviran, namješten, centar, garaža, planina, luksuz), log transformacija
- **Modeliranje:** Ridge regresija s regularizacijom, Random Forest, Gradient Boosting i poređenje uz cross-validation
- **Analiza grešaka i interpretacija modela**
- **Web aplikacija:** Streamlit (`app.py`)

## Struktura

```
├── app.py                     # Streamlit web aplikacija
├── prikupi_oglase.py          # skripta: tekst sa olx.ba → CSV
├── stanovi_olx.ipynb          # glavni notebook: pravi podaci, modeli, analiza grešaka
├── stanovi_cijene.ipynb       # prvi notebook: osnove na sintetičkim podacima
├── generisi_podatke.py        # generator sintetičkih podataka za vježbu
├── data/
│   ├── stanovi_olx.csv        # sirovi prikupljeni oglasi
│   └── stanovi_ocisceno.csv   # očišćeni podaci (koristi ih app.py)
├── sirovi/                    # kopirani tekst stranica, po kantonima/regijama
├── images/
└── requirements.txt
```

## Pokretanje

```bash
pip install -r requirements.txt

# 1. (opcionalno) ponovo napravi CSV iz fajlova u sirovi/
python prikupi_oglase.py

# 2. notebook: čišćenje, modeli, analiza; pravi data/stanovi_ocisceno.csv
jupyter notebook stanovi_olx.ipynb

# 3. web aplikacija
streamlit run app.py
```

## O podacima

- Oglasi su prikupljeni u decembru 2026. sa olx.ba (kategorija *Stanovi i apartmani*, samo prodaja).
- Oglasi s cijenom **"Na upit"** nisu korišteni. Takvih je bilo preko 500, uglavnom od agencija i investitora.
- **Zapadnohercegovački kanton nije uključen:** svih 74 prikupljena oglasa (Široki Brijeg, Ljubuški, Grude, Posušje) imaju cijenu "Na upit".
- Cijene su **tražene cijene iz oglasa**, a ne stvarne cijene po kojima su stanovi prodani.
- `data/stanovi_bih.csv` je sintetički dataset korišten samo za učenje u `stanovi_cijene.ipynb`.

## Ograničenja i plan

Model ne zna sprat, stanje zgrade ni tačno naselje unutar grada, pa je procjena okvirna.

- [ ] Naselje iz naslova oglasa (Grbavica, Stup, Marijin Dvor, Dobrinja...)
- [ ] Više oglasa iz manjih gradova
- [ ] iOS aplikacija (Create ML → Core ML → SwiftUI)

## Tehnologije

Python · pandas · NumPy · scikit-learn · Matplotlib · Jupyter · Streamlit · Git

## Autor
- Kemal Beganović - Student 3. godine softverskog inženjerstva - Politehnički fakultet Univerziteta u Zenici
- Podaci su skupljeni sa OLX stranice u periodu od 10.12.2026. godine do 15.12.2026.
