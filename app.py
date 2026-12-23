"""
Streamlit aplikacija: procjena cijene stana u BiH.

Pokretanje lokalno:   streamlit run app.py
Podaci:               data/stanovi_ocisceno.csv (pravi ga notebook stanovi_olx.ipynb)
"""
import numpy as np
import pandas as pd
import streamlit as st
from sklearn.linear_model import RidgeCV
from sklearn.model_selection import KFold, cross_val_predict

PODACI = "data/stanovi_ocisceno.csv"
MIN_OGLASA = 5
OSOBINE = ["novogradnja", "renoviran", "namjesten", "centar", "garaza_parking", "planina", "luksuz"]
NAZIVI_OSOBINA = {
    "novogradnja": "Novogradnja",
    "renoviran": "Renoviran / adaptiran",
    "namjesten": "Namješten / opremljen",
    "centar": "U centru grada",
    "garaza_parking": "Garaža / parking",
    "planina": "Planinski apartman (Bjelašnica, Jahorina, Vlašić, Trebević)",
    "luksuz": "Luksuzan / penthouse",
}


# ---------- Model (ista logika kao u notebooku) ----------

OPCINE = ["Centar", "Stari Grad", "Novo Sarajevo", "Novi Grad"]


def pripremi_X(df, kolone=None):
    """Pretvara oglase u brojeve za model (one-hot za grad, općinu, regiju i entitet)."""
    df = df.assign(opcina=df["opcina"].fillna("").replace("nema", "") if "opcina" in df else "")
    X = pd.get_dummies(df[["kvadratura", "broj_soba"] + OSOBINE + ["grad_grupa", "opcina", "regija", "entitet"]],
                       columns=["grad_grupa", "opcina", "regija", "entitet"], dtype=int)
    X = X.drop(columns=["opcina_"], errors="ignore")   # prazna općina = nepoznata
    X["kvadratura"] = np.log(X["kvadratura"])
    if kolone is not None:
        X = X.reindex(columns=kolone, fill_value=0)
    return X


@st.cache_resource
def treniraj_model():
    df = pd.read_csv(PODACI)
    broj = df["grad"].value_counts()
    df["grad_grupa"] = df["grad"].where(df["grad"].map(broj) >= MIN_OGLASA, "Ostali")

    X = pripremi_X(df)
    y = np.log(df["cijena_km"])
    model = RidgeCV(alphas=np.logspace(-2, 2, 20)).fit(X, y)

    # Tipična greška modela na oglasima koje nije vidio (5-fold cross-validation)
    pred = np.exp(cross_val_predict(RidgeCV(alphas=np.logspace(-2, 2, 20)), X, y,
                                    cv=KFold(5, shuffle=True, random_state=42)))
    greska = float(np.median(np.abs(pred / df["cijena_km"] - 1)))

    return model, list(X.columns), df, greska


def procijeni(model, kolone, df, grad, kvadratura, broj_soba, osobine, opcina=""):
    red = df[df["grad"] == grad].iloc[0]
    grad_grupa = grad if grad in set(df["grad_grupa"]) else "Ostali"
    unos = pd.DataFrame([{"kvadratura": kvadratura, "broj_soba": broj_soba,
                          **{o: int(osobine.get(o, False)) for o in OSOBINE},
                          "grad_grupa": grad_grupa, "opcina": opcina,
                          "regija": red["regija"], "entitet": red["entitet"]}])
    return float(np.exp(model.predict(pripremi_X(unos, kolone))[0]))


def km(iznos):
    return f"{iznos:,.0f} KM".replace(",", ".")


# ---------- Izgled stranice ----------

st.set_page_config(page_title="Procjena cijene stana u BiH", page_icon="🏠", layout="centered")
st.title("🏠 Procjena cijene stana u BiH")
st.caption("Model mašinskog učenja treniran na stvarnim oglasima sa olx.ba i GoHome.ba (decembar 2026).")

model, kolone, df, greska = treniraj_model()

gradovi = sorted(df["grad"].unique())
lijevo, desno = st.columns(2)
with lijevo:
    grad = st.selectbox("Grad", gradovi, index=gradovi.index("Sarajevo") if "Sarajevo" in gradovi else 0)
    opcina = ""
    if grad == "Sarajevo":
        izbor = st.selectbox("Općina", OPCINE + ["Ne znam"])
        opcina = "" if izbor == "Ne znam" else izbor
    kvadratura = st.number_input("Kvadratura (m²)", min_value=15.0, max_value=250.0, value=60.0, step=1.0)
    broj_soba = st.selectbox("Broj soba", [1.0, 1.5, 2.0, 2.5, 3.0, 4.0, 5.0], index=2,
                             format_func=lambda s: f"{s:g}")
with desno:
    st.markdown("**Osobine stana**")
    osobine = {o: st.checkbox(naziv) for o, naziv in NAZIVI_OSOBINA.items()}

if grad == "Sarajevo" and not opcina:
    # "Ne znam": prosjek općina, ponderisan brojem oglasa u svakoj
    udio = df.loc[df["opcina"].isin(OPCINE), "opcina"].value_counts(normalize=True)
    cijena = sum(w * procijeni(model, kolone, df, grad, kvadratura, broj_soba, osobine, op) for op, w in udio.items())
else:
    cijena = procijeni(model, kolone, df, grad, kvadratura, broj_soba, osobine, opcina)
regija = df.loc[df["grad"] == grad, "regija"].iloc[0]

st.divider()
st.metric("Procijenjena cijena", km(cijena), help="Procjena modela, ne stvarna tržišna vrijednost.")
st.write(f"Raspon: **{km(cijena * (1 - greska))} – {km(cijena * (1 + greska))}** "
         f"· {cijena / kvadratura:,.0f} KM/m² · {(opcina + ', ') if opcina else ''}{regija}".replace(",", "."))

broj_u_gradu = (df["grad"] == grad).sum()
if broj_u_gradu < MIN_OGLASA:
    st.info(f"Za {grad} ima samo {broj_u_gradu} oglas(a), pa se procjena najviše oslanja na regiju ({regija}).")

slicni = df[(df["grad"] == grad) & df["kvadratura"].between(kvadratura * 0.8, kvadratura * 1.2)]
if opcina and "opcina" in df:   # slični oglasi u istoj općini
    slicni = slicni[slicni["opcina"] == opcina]
if len(slicni):
    with st.expander(f"Slični oglasi u gradu {grad} ({len(slicni)})"):
        st.dataframe(slicni[["kvadratura", "broj_soba", "cijena_km"]]
                     .sort_values("kvadratura").rename(columns={"kvadratura": "m²", "broj_soba": "sobe",
                                                                "cijena_km": "cijena (KM)"}),
                     hide_index=True)

with st.expander("Kako radi model?"):
    st.markdown(f"""
- **Podaci:** {len(df)} oglasa iz {df['grad'].nunique()} gradova BiH, očišćeni od duplikata i grešaka
- **Model:** Ridge regresija nad logaritmom cijene (scikit-learn)
- **Ulazi:** grad, općina (Sarajevo), regija/kanton, entitet, kvadratura, broj soba i ključne riječi iz oglasa
- **Tipična greška:** oko {greska:.0%} (medijan, 5-fold cross-validation)

Model ne zna sprat, stanje zgrade ni tačno naselje, pa procjenu treba uzeti kao okvirnu.
""")
