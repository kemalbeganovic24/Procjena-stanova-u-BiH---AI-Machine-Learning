# 🏠 Predviđanje cijena stanova u BiH

Model mašinskog učenja koji procjenjuje cijenu stana u KM na osnovu grada, kvadrature, broja soba, sprata, godine izgradnje, stanja i opremljenosti.

![Stvarne vs predviđene cijene](images/rezultati.png)

## Rezultati

| Model | MAE (KM) | RMSE (KM) | R² |
|---|---|---|---|
| Baseline (prosječna cijena) | 76.158 | 102.883 | -0.02 |
| Linearna regresija | 28.457 | 41.872 | 0.83 |
| **Linearna regresija (log cijene)** | **22.551** | **31.389** | **0.91** |

Logaritamska transformacija smanjuje grešku za ~20%, jer grad i stanje stana utiču na cijenu **procentualno**, a ne fiksnim iznosom.

## Šta projekat pokazuje

- **Čišćenje podataka:** cijene u tekstualnom formatu (`"159.000 KM"`, `"Po dogovoru"`), različiti nazivi istog grada, sprat kao tekst (`"Prizemlje"`, `"4. sprat"`), duplikati, nedostajuće vrijednosti i greške u unosu
- **EDA:** raspodjela cijena, odnos kvadrature i cijene, cijena po m² po gradovima
- **Feature engineering:** one-hot encoding, izbjegavanje data leakage-a, log transformacija
- **Evaluacija:** train/test split, baseline model, MAE / RMSE / R², interpretacija koeficijenata

## Struktura

```
├── data/stanovi_bih.csv       # dataset (1540 oglasa, nečist)
├── generisi_podatke.py        # skripta koja generiše dataset
├── stanovi_cijene.ipynb       # glavni notebook
├── images/rezultati.png
└── requirements.txt
```

## Pokretanje

```bash
pip install -r requirements.txt
jupyter notebook stanovi_cijene.ipynb
```

Može i bez instalacije: otvori notebook u [Google Colabu](https://colab.research.google.com/) i uploaduj `data/stanovi_bih.csv`.

## O podacima

> ⚠️ Trenutni dataset je **sintetički**: generisan je skriptom `generisi_podatke.py` po okvirnim odnosima cijena na tržištu BiH i namjerno "zaprljan" da liči na stvarne oglase. Brojevi u rezultatima zato ne predstavljaju stvarno tržište.

## Plan

- [ ] Prikupiti stvarne oglase (olx.ba, nekretnine.ba)
- [ ] Dodati općinu/naselje i udaljenost od centra
- [ ] Uporediti sa Random Forest i Gradient Boosting modelima
- [ ] Jednostavan UI za procjenu cijene (Streamlit)

## Tehnologije

Python · pandas · NumPy · scikit-learn · Matplotlib · Jupyter
