# Tekmovanja — upravljalec šolskega atletskega tekmovanja

Lokalna spletna aplikacija (FastAPI + SQLite) za vodenje šolskega atletskega
tekmovanja: šole, discipline, učenci, rezultati, rekordi, štartne liste,
pošiljanje e-pošte in uvoz CSV.

Aplikacija teče **lokalno v vašem računalniku** in jo odprete v brskalniku —
nič se ne pošilja na internet. Internet potrebujete samo, če želite pošiljati
e-pošto šolam (SMTP).

Vmesnik je preprost in namenjen tudi uporabnikom, ki niso vešči računalnika:
vse poteka s kliki, brez ukazne vrstice.

---

## 0. Postavitev na nov računalnik (Windows) — vse v nekaj korakih

### 0.1 Predpogoji: namesti Git (Python poskrbi skripta)

Najprej namesti **Git** (potreben za `git clone`) z uradne strani:

**https://git-scm.com/install/windows**

Ob namestitvi pusti privzete nastavitve (klikaj **Next** do konca). Po koncu
odpri novo okno **PowerShell** in preveri, da je Git nameščen:

```powershell
git --version
```

**Python ti ni treba namestiti vnaprej** — če ga `zagon.cmd` ne najde, ga
namesti sam: z uradnega python.org installerja, **samo za tega uporabnika
(per-user), brez admin gesla**, in ga doda na PATH. Če ga vseeno želiš
namestiti ročno: z https://www.python.org/downloads/ in med namestitvijo
**obkljukaj "Add python.exe to PATH"**. Preveri:

```powershell
python --version
```

### 0.2 Kloniraj repo (git clone)

Odpri **PowerShell** (ali `cmd`) in poženi:

```powershell
cd $env:USERPROFILE\Documents   # ali katero koli mapo po želji
git clone https://github.com/CusinM15/tekmovanja.git
cd tekmovanja
```

> Pri HTTPS clone te GitHub prvič vpraša za uporabniško ime in geslo —
> za geslo vpiši svoj **Personal Access Token** (ne običajnega gesla).
> Če želiš to narediti samo enkrat in potem vpisovati manj, lahko po
> klonu nastaviš še:
>
> ```powershell
> git config credential.helper manager
> ```

### 0.3 Prvi zagon z enim klikom

**Najlažje (dvoklik):** dvoklikni na **`zagon.cmd`** v mapi projekta.
Skripta sama poskrbi za vse: ustvari `venv` (samo prvič) → požene
aplikacijo. Po nekaj sekundah odpri v brskalniku:

**http://127.0.0.1:8000/**

> Windows včasih vpraša: *"Do you want to allow this app to make
> changes to your device?"* → klikni **Da**.

**Rocno v PowerShell (isti zagon, brez .cmd):** `zagon.ps1` je ista
skripta, ki jo kliče `zagon.cmd`. Če jo želiš zagnati neposredno,
odpri **PowerShell** v mapi projekta in poženi:

```powershell
powershell -ExecutionPolicy Bypass -File .\zagon.ps1
```

(opcijsko `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` in
potem samo `.\zagon.ps1`). Skripta sama najde mapo projekta, zato jo
lahko zaženeš tudi iz katerega koli drugega imenika.

### 0.4 Desktop ikona (opcijsko, priporočeno)

Da app zaženeš vsakič z enega klika na namizju (brez iskanja mape):

```powershell
cd C:\Pot\do\tekmovanja        # v mapo, kamor si kloniral
powershell -ExecutionPolicy Bypass -File .\desktop_kratice.ps1
```

Skripta na namizju ustvari ikono **`tekmovanja`**. Dvoklik jo zažene in
odpre brskalnik na `http://127.0.0.1:8000`. To narediš samo enkrat.

> Če ikono premakneš, najprej izbrišeš repo (ali ga premakneš), izbriši
> ikono in `tekmovanja_run.cmd` z namizja ter `desktop_kratice.ps1`
> zaženi znova — ikona zopet kaže na pravo pot.

### 0.5 Zagon na drugem računalniku na hitro

Ko enkrat imaš Git, Python in to repo klonirano, zadošča:

1. `git clone ...` (ali `git pull origin main` za posodobitev),
2. enkrat `venv\Scripts\pip install -r requirements.txt`,
3. dvoklik na **`zagon.cmd`**,
4. po želji **`desktop_kratice.ps1`** za ikono na namizju.

## 1. Zagon (lokalno)

### Predpogoji

- **Python 3.10+** (testirano na 3.12/3.13)

### Ustvarjanje okolja in zagon

```bash
python -m venv venv
venv\Scripts\pip install -r requirements.txt     # Windows
./venv/bin/pip install -r requirements.txt        # Linux / macOS

venv\Scripts\python run.py                        # Windows
./venv/bin/python run.py                          # Linux / macOS
```

Po nekaj sekundah odprite v brskalniku: **http://127.0.0.1:8000/**

---

## 2. Kako uporabljati (vmesnik)

Vse je v enem oknu z zavihki:

| Zavihek | Kaj počne |
|---|---|
| 📊 Pregled | Števci: šole, učenci, discipline, rezultati, rekordi |
| 🏫 Šole | Dodajanje, urejanje, odstranjevanje šol |
| 👦 Učenci | Dodajanje, urejanje, brisanje, iskanje, uvoz CSV |
| 🏃 Discipline | Dodajanje, urejanje, odstranjevanje disciplin |
| ⏱️ Rezultati | Vnos, urejanje in brisanje rezultatov tekmovanja |
| 🥇 Rekordi | Dodajanje, urejanje in brisanje najboljših rezultatov + pogled "Najboljši po disciplinah" |
| 📋 Štartne liste | Ustvarjanje štartnih list (disciplina, razred, datum, učenci) |
| 🗄️ Uvoz in pošta | CSV predloga, uvoz, pošiljanje povabil/rezultatov, SMTP, brisanje podatkov |

### Ob prvem zagonu

Baza se samodejno napolni s:

- **5 šolami** (OŠ Žirovnica, OŠ Prežihov Voranc, OŠ Koroška Bela,
  OŠ Josipa Vandota Kranjska Gora, OŠ 16. decembra Mojstrana),
- **8 disciplinami** (tek 60m, tek 400m, skok v daljino, met vorteksa — za fante in punce),
- **10 vzorčnimi učenci**, nekaj rezultati in rekordi — da lahko takoj preizkusite app.

Seed je **idempotenten**: tudi če določena šola ali disciplina manjka, se ob
naslednjem zagonu doda. Učenci in rekordi se dodajo samo, če jih še ni.

### Urejanje učencev

Pri vsakem učencu lahko s klikom:
- **✏️ Uredi** — popraviš tipkarsko napako v imenu, priimku, razredu, spolu ali šoli,
- **🗑️ Izbriši** — trajno odstraniš učenca (skupaj z njegovimi rezultati in rekordi).

### Brisanje podatkov tekmovanja

Gumb **🗑️ Počisti podatke tekmovanja** (zavihek *Uvoz in pošta*) trajno
izbriše učence in rezultate tekmovanja. **Šole, discipline in rekordi
(najboljši rezultati) ostanejo.** Za potrditev je treba vpisati `DA`.

---

## 3. Kje so podatki

- Podatki so v datoteki `tekmovanja.db` v mapi projekta (gitignorano).
- Nastavitve SMTP (če jih shranite v vmesniku) so v `config.json` zunaj
  mape projekta — **gesla se nikoli ne shranjujejo v git**.

---

## 4. Pošiljanje e-pošte (SMTP, neobvezno)

V zavihku **Uvoz in pošta → ⚙️ Nastavitve e-pošte** vnesite svoj Arnes
poštni račun:

- strežnik: `smtp.arne.gov.si`
- vrata: `587`
- uporabniško ime: vaša šolska e-pošta
- geslo

Nato lahko s klikom pošljete **povabila s CSV predlogo** vsem aktivnim šolam
in po koncu tekmovanja še **rezultate**.

---

## 5. Uvoz učencev iz CSV

1. V zavihku *Uvoz in pošta* kliknite **📥 Prenesi prazno predlogo (CSV)**.
2. Predlogo pošljete šolam; one jo izpolnijo in vrnejo.
3. Izpolnjeno datoteko uvozite z **📄 Uvozi izpolnjeno CSV**.

Stolpci: `First Name, Last Name, School, Grade, Gender, Discipline (ID)`
(razred: `2.r` ali `3.r`, spol: `M` ali `Ž`).

V stolpec **Discipline (ID)** šola vpiše **ID discipline** iz tabele na vrhu
predloge (npr. `1` za tek 60 m — fantje); en učenec je lahko v več disciplinah
(loči z razmikom, npr. `1 3`). Uvoz učencev samodejno vpiše tudi na štartne
liste — nastopi se potem vidijo v karticah na zavihku **Rezultati** kot `x/N`
(x = učenci z rezultatom, N = vsi nastopajoči za tisti razred).

---

## 6. Odpravljanje težav

| Težava | Rešitev |
|---|---|
| Vrata 8000 so zasedena | Drug program uporablja 8000. Ustavite ga ali spremenite port v `run.py`. |
| `Errno 98: Address already in use` | Kot zgoraj; na Windows: `netstat -ano | findstr :8000`, končajte PID. |
| `ModuleNotFoundError` | Ponovite `pip install -r requirements.txt`. |
| "Python ni bil najden" | Skripta Python poišče na PATH in v znanih mapah (`%LOCALAPPDATA%\Programs\Python`, `C:\Python*`, `Program Files`), preskoči Microsoft Store "okence" in ga, če ga ni nikjer, **namesti sama** — z uradnega python.org installerja **per-user (brez admin gesla)** in ga doda na PATH. Če se namestitev ne izvede (ni interneta / blokirano), namesti Python ročno po korakih v razdelku **0.1** in nato znova poženi `zagon.cmd`. |
| Star UI v brskalniku | Osvežite z **Ctrl+Shift+R** (trdi reload). |
| Podatki šol se ne pokažejo | Preverite, da je `tekmovanja.db` v mapi projekta; seed se izvede ob zagonu. |

---

## 7. Za razvijalce

- Vstopna točka: `run.py` (uvicorn, `reload=True`).
- Koda: `app/main.py` (vsi API konci), `app/models.py` (podatkovni modeli),
  `app/database.py` (SQLite), `app/settings.py` (nastavitve + privzeti podatki),
  `static/index.html` (celoten vmesnik, brez build koraka).
- Podatkovna baza: SQLite prek SQLAlchemy; ob zagonu se tabele samodejno
  ustvarijo (obstoječi podatki se nikoli ne brišejo).
- Testiranje API-ja: `http://127.0.0.1:8000/docs` (Swagger).

Licenca: MIT (glej `LICENSE`).

---

## ☕ Podpri projekt

Če ti je aplikacija v pomoč, mi lahko kupiš kavo prek PayPalla:

[![Donate with PayPal](https://www.paypalobjects.com/en_US/i/btn/btn_donateCC_LG.gif)](https://www.paypal.com/ncp/payment/XC7LTYXAWUQMW)