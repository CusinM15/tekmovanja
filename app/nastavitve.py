"""Nastavitve tekmovanja: ime tekmovanja, ime za rekorde ter logotip in slika,
ki sta prikazana na prvi strani PDF rezultatov (Pošlji rezultate šolam).

Podatki se hranijo lokalno v static/nastavitve.json; slike v static/ (privzete)
oziroma static/uploads/ (naložene). Nič ni v config.json, nič ni v bazi.
"""
import os
import json
from pathlib import Path

_DIR = Path(__file__).resolve().parent.parent / "static"
_UPLOAD = _DIR / "uploads"
_FILE = _DIR / "nastavitve.json"

_DEFAULTS = {
    "ime_sole": "OŠ Toneta Čufarja Jesenice",   # šola, ki organizira (v glavi PDF-ov)
    "tekmovanje_title": "STANKOV MEMORIAL",
    "rekordi_title": "SUPER STANKO",
    "kraj_datum": "Jesenice, 2. 10. 2025",
    "logo": "ostcj_logo.png",      # relativno na static/
    "slika": "ostcj_slika.jpeg",
    "razpis": None,                # PDF razpisa, relativno na static/ (None = ni naložen)
    # Slike na straneh REKORDOV (zadnji dve strani PDF rezultatov, po vzoru
    # Rezultati 2025.docx) — vse so nastavljive na strani Nastavitve:
    "rekordi_od_leta": "2022",     # "(naj rezultati od leta 2022 – 2. razred)"
    "rekordi_logo": "slike/rekordi_logo.png",
    "rekordi_vortex": "slike/rekordi_vortex.jpeg",   # met vorteksa
    "rekordi_stadion": "slike/rekordi_stadion.jpeg", # tek 60m
    "rekordi_teki": "slike/rekordi_teki.jpeg",       # tek 400m
    # Besedilo e-pošte, ki jo app pošlje (nastavljivo na strani Nastavitve).
    # {podpis} se zamenja z imenom pošiljatelja iz Nastavitev e-pošte.
    "mail_povabila": ("Pozdravljeni,\n\n"
        "vabimo vas k prijavi učencev na Stankov memorial.\n\n"
        "V prilogi je Excel predloga (prijava_ucencev.xlsx). Odprite jo v Excelu — "
        "v prvi vrstici (»ŠOLA«) je že izpolnjeno ime vaše šole. Svojega ne "
        "spreminjajte, razen če je ime šole napačno.\n\n"
        "V Excel tabeli (stolpci Ime, Priimek, Razred, Spol, Discipline (ID)) vnesite "
        "za vsakega učenca ENO vrstico:\n"
        "- Ime in priimek (npr. Ana Novak)\n"
        "- Razred: samo 2 ali 3 (brez .r)\n"
        "- Spol: M (fant) ali Ž (punca)\n"
        "- Discipline: ID-ji iz razpredelnice zgoraj (1 = tek 60m, 2 = tek 400m, "
        "3 = skok v daljino, 4 = met vorteksa), ločeni s presledkom (npr. 1 2). "
        "Vsak učenec naj nastopa v NAJVEČ 2 disciplinah.\n\n"
        "Ne spreminjajte glave. Shranite datoteko (prijava_ucencev.xlsx) in jo "
        "vrnite organizatorju.\n\n"
        "V prilogi je tudi razpis tekmovanja.\n\n"
        "Hvala in lep pozdrav,\n{podpis}"),
    "mail_rezultati": ("Pozdravljeni,\n\n"
        "prilagamo rezultate tekmovanja Stankov memorial za vašo šolo.\n\n"
        "Lep pozdrav,\n{podpis}"),
}


def _load() -> dict:
    d = dict(_DEFAULTS)
    if _FILE.exists():
        try:
            with open(_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, dict):
                for k in _DEFAULTS:
                    if k in data:
                        d[k] = data[k]
        except (json.JSONDecodeError, IOError):
            pass
    return d


def get() -> dict:
    return _load()


def save_update(podatki: dict) -> dict:
    """Združi podano z obstoječim in shrani. Vrne posodobljeno stanje."""
    d = _load()
    for k in _DEFAULTS:
        if k in podatki and podatki[k] is not None:
            d[k] = podatki[k]
    _UPLOAD.mkdir(parents=True, exist_ok=True)
    with open(_FILE, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=2)
    return d


def abs_path(rel: str) -> Path:
    """Absolutna pot slike pod static/; prepreči uhajanje izven static/."""
    p = (_DIR / str(rel)).resolve()
    pre = _DIR.resolve()
    return p if str(p).startswith(str(pre)) else _DIR / _DEFAULTS.get(rel if rel in _DEFAULTS else "logo", "ostcj_logo.png")


def obstajajo_privzete() -> bool:
    """Ali obstajata privzeta logotip in slika (za prvi zagon)."""
    return (_DIR / str(_DEFAULTS["logo"])).exists() and (_DIR / str(_DEFAULTS["slika"])).exists()