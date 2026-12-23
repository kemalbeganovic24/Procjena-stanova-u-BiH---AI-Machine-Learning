# Procjena cijena stanova u BiH: Machine Learning

Model mašinskog učenja koji procjenjuje cijenu stana u KM na osnovu grada, općine (za Sarajevo), regije, kvadrature, broja soba i osobina iz teksta oglasa. Treniran je na **2.474 stvarna oglasa** sa olx.ba i GoHome.ba iz cijele Bosne i Hercegovine, koje sam sam prikupio i očistio.

Model radi na tri mjesta: u Jupyter notebooku, kao **Streamlit web aplikacija** i kao **iOS aplikacija** sa Core ML-om, koja radi i bez interneta.

🔗 **Probaj aplikaciju:** [procjena-stanova-u-bih.streamlit.app](https://procjena-stanova-u-bih.streamlit.app)

![Cijene po regijama](images/cijene_po_regiji.png)

## Ukratko

| | |
|---|---|
| **Podaci** | 2.474 oglasa nakon čišćenja (1.897 olx.ba + 577 GoHome.ba), 77 gradova, FBiH, RS i Brčko distrikt |
| **Period oglasa** | januar 2025 – decembar 2026 |
| **Najbolji model** | Gradient Boosting nad logaritmom cijene, sa općinom za Sarajevo |
| **R²** | 0,76 |
| **Tipična greška** | 13,4% (medijan, 5-fold cross-validation) |

## Rezultati

Svi modeli su ocijenjeni **5-fold cross-validationom**, tako da je svaki oglas jednom bio u testnom skupu.

| Model | MAE (KM) | R² | Medijan greške |
|---|---|---|---|
| Baseline (prosječna cijena) | 118.609 | 0,00 | 37,0% |
| Ridge regresija (log) | 52.447 | 0,75 | 13,5% |
| Gradient Boosting (log) | 50.934 | 0,76 | 13,8% |
| Ridge (log) + općina | 51.489 | 0,76 | 13,3% |
| **Gradient Boosting (log) + općina** | **50.168** | **0,76** | **13,4%** |

- Svi modeli su višestruko bolji od baselinea, ali razlike između Ridge regresije i Gradient Boostinga su male. Na ovoliko podataka jednostavan linearni model je skoro jednako dobar kao stabla.
- Podaci o liftu, balkonu, grijanju i spratu skoro ništa nisu popravili, pa ih aplikacije ne koriste.

### Općina u Sarajevu

![Sarajevo po općinama](images/opcine_sarajevo.png)

Za Sarajevo je sam grad preširok pojam: kvadrat u Novom Gradu je oko 1.000 KM jeftiniji nego u Centru. Kad model dobije općinu, srednja greška za sarajevske stanove pada sa **15,3% na 14,4%** (MAE sa 80.930 na 77.732 KM). Općina se koristi samo za Sarajevo, jer drugi gradovi nemaju dovoljno oglasa po općini.

### Gdje model griješi

- **Luksuzni stanovi i penthouse**: tekst oglasa ne opisuje koliko je stan ekskluzivan.
- **Stari ili devastirani stanovi u manjim mjestima**: mnogo su jeftiniji od prosjeka grada.
- **Pogrešno uneseni podaci u oglasu**: npr. naslov kaže 61 m², a opis 29 m².
- **Kantoni sa malo oglasa** (Posavski, Bosansko-podrinjski, Zapadnohercegovački i Kanton 10 imaju po 1–2 oglasa): model nema iz čega učiti.

## Šta sam otkrio u podacima

- **Masovno ponovo objavljeni stari oglasi.** Na GoHome.ba je 122 oglasa sa nekretnine.ba imalo isti datum, a stare cijene iz ranijih godina. Zbog njih su cijene sa GoHome-a izgledale upola niže nego na olx.ba. Pravilo koje to hvata: više od 25 oglasa istog izvora istog dana se uklanja.
- **„Na upit" kod novogradnje.** Svi oglasi većeg investitora na olx.ba (74 oglasa) nemaju cijenu, pa ne mogu ući u model.
- **Isti stan na više portala.** Duplikati se prepoznaju po gradu, cijeni, kvadraturi i početku opisa.
- **Iznajmljivanje i nepotpuni oglasi.** Od sirovih stranica olx.ba preskočeno je 1.560 oglasa za iznajmljivanje, 1.273 bez cijene i 143 nepotpuna.

## Poređenje sa zvaničnom statistikom

Prema Agenciji za statistiku BiH, prosječna cijena **prodatih novih stanova** u Q2 2026 bila je **3.311 KM/m²** (7,3% više nego godinu ranije). Medijan u mojim podacima je **4.298 KM/m²**. Razlika ima tri razloga:

1. **Tražena, a ne prodajna cijena.** Oglas pokazuje koliko prodavač traži, a kupac se često spusti.
2. **Više Sarajeva.** Oko 40% oglasa je iz Kantona Sarajevo, gdje je kvadrat najskuplji (medijan 5.600 KM/m²).
3. **Različita grupa stanova.** Statistika gleda samo nove stanove, a moji podaci uključuju i polovne.

## Ograničenja

- Model predviđa **traženu cijenu iz oglasa**, ne stvarnu prodajnu cijenu.
- Oglasi su prikupljeni **ručno kopiranjem stranica**, pa je to snimak tržišta u jednom trenutku. Za nove podatke postupak treba ponoviti.
- Lokacija je gruba: grad, općina za Sarajevo i regija. Ulica, sprat i stanje zgrade nisu u modelu.
- Za manje gradove ima malo oglasa, pa je procjena tamo nesigurnija.
- iOS aplikacija koristi model istreniran u **Create ML-u** (Apple bira algoritam automatski), pa njeni brojevi nisu isti kao brojevi iz notebooka.
- Validacija je nasumična (cross-validation). Provjera na najnovijim oglasima, odvojenim po vremenu, još nije urađena.

## Šta projekat pokazuje

- **Prikupljanje podataka:** Python skripte (`prikupi_oglase.py`, `prikupi_gohome.py`) koje tekst stranica pretvaraju u CSV. Regija se uzima iz strukture foldera, a općina iz imena fajla.
- **Čišćenje podataka:** spajanje dva izvora, duplikati, outlieri po cijeni po m², masovno ponovo objavljeni oglasi.
- **Feature engineering:** regija, entitet, općina, ključne riječi iz teksta (novogradnja, renoviran, namješten, centar, garaža, planina, luksuz), log transformacija cijene i kvadrature.
- **Modeliranje:** Ridge, Random Forest i Gradient Boosting, poređenje uz cross-validation i baseline.
- **Analiza grešaka i interpretacija modela.**
- **Aplikacije:** Streamlit (`app.py`) i iOS (SwiftUI + Core ML).

## Struktura

```
├── app.py                     # Streamlit web aplikacija
├── prikupi_oglase.py          # tekst stranica olx.ba → data/stanovi_olx.csv
├── prikupi_gohome.py          # tekst stranica GoHome.ba → data/stanovi_gohome.csv
├── stanovi_v4.ipynb           # glavni notebook: olx + GoHome, općine, modeli
├── stanovi_v3.ipynb           # spajanje olx.ba i GoHome.ba
├── stanovi_olx.ipynb          # V2: samo olx.ba
├── stanovi_cijene.ipynb       # V1: osnove na sintetičkim podacima
├── data/
│   ├── stanovi_olx.csv        # sirovi oglasi sa olx.ba
│   ├── stanovi_gohome.csv     # sirovi oglasi sa GoHome.ba
│   ├── stanovi_v3_svi.csv     # spojeni i očišćeni oglasi sa svim kolonama
│   └── stanovi_ocisceno.csv   # podaci za app.py i Create ML
├── sirovi/                    # kopirane stranice olx.ba, po kantonima i regijama
├── sirovi_gohome/             # kopirane stranice GoHome.ba
├── images/
└── requirements.txt
```

## Pokretanje

```bash
pip install -r requirements.txt

# 1. (opcionalno) ponovo napravi CSV iz kopiranih stranica
python prikupi_oglase.py
python prikupi_gohome.py

# 2. otvori stanovi_v4.ipynb i pokreni sve ćelije (Run All)

# 3. pokreni web aplikaciju
streamlit run app.py
```

## Tehnologije

Python · pandas · NumPy · scikit-learn · Matplotlib · Jupyter · Streamlit · Create ML · Core ML · SwiftUI

---

Napravio **Kemal Beganović**, student softverskog inženjerstva, Politehnički fakultet Univerziteta u Zenici.
