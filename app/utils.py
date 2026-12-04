"""
Utility functions for the Tekmovanja app.
"""

import os
from datetime import datetime
from typing import List
from app.settings import app_config
from app.database import get_session
from app.models import School, Discipline, Pupil, CompetitionEvent, Record, StartList, SchoolStatus

DB = None


def enota_za_disciplino(ime):
    """Enota rezultata glede na disciplino: met vorteksa → m, skok v daljino → cm, drugo → s."""
    n = (ime or "").replace("♂", "").replace("♀", "").lower()
    if "vorteksa" in n:
        return "m"
    if "skok v daljino" in n:
        return "cm"
    return "s"


def cas_lepo(t, ime):
    """Lep izpis rezultata, enak kot v UI (JS casLepo):
    - teki ≥ 60 s → '1:19.00' (mm:ss, pika, brez enote)
    - sicer → številka z vejico + enota (npr. '10,50 s', '28,50 m', '321,00 cm')."""
    if t is None:
        return ""
    e = enota_za_disciplino(ime)
    if e == "s" and t >= 60:
        m = int(t // 60)
        rem = t - m * 60
        s = f"{rem:.2f}"
        if rem < 10:
            s = "0" + s
        return f"{m}:{s}"
    return f"{t:.2f}".replace(".", ",") + " " + e


def get_db_session():
    """Get a database session."""
    global DB
    if DB is None:
        from app.database import get_session
        DB = get_session()
    return DB()


def generate_csv_template() -> str:
    """
    Generate a CSV template for school data collection.
    """
    template = (
        "*** NAVODILA — KAKO IZPOLNIŠ DATOTEKO ***\n"
        "1. V polje »ŠOLA« zgoraj vpiši ime svoje šole (SAMO ENKRAT).\n"
        "2. Vsako vrstico spodaj izpolni za ENEGA učenca (razred: 2 ali 3; spol: M ali Ž;\n"
        "   Discipline: ID-je 1-4 iz tabele, ločene s presledkom npr. 1 2 4. VAŽNO: vsak\n"
        "   učenec naj nastopa v NAJVEČ 2 disciplinah — če jih vpišeš več, se po uvozu\n"
        "   upošteva zgolj prvi dve).\n"
        "3. Datoteko shrani in vrni organizatorju.\n\n"
        "ŠOLA:\n<ime svoje šole>\n\n"
        "ID,Disciplina (šport)\n"
        "1,tek 60m\n2,tek 400m\n3,skok v daljino\n4,met vorteksa\n\n"
        "Ime, Priimek, Razred, Spol, Discipline (ID)\n"
    )
    # UTF-8 BOM (\ufeff) — da Windows Excel/Notepad prepozna UTF-8 in š/ž/č niso pokvarjeni.
    return "\ufeff" + template


def _brez_ikone(name):
    """Odstrani ikono ♂/♀ s konca imena discipline (npr. 'tek 60m ♂' -> 'tek 60m')."""
    import re
    if not name:
        return ""
    return re.sub(r"\s*[♂♀]\s*$", "", name).strip()


def records_csv_template(disciplines) -> str:
    """Prazna CSV predloga za uvod rekordov (najboljših rezultatov)."""
    # Vsako disciplino le ENKRAT, v STABILNEM standardnem vrstnem redu
    # (tek 60m, tek 400m, skok v daljino, met vorteksa). Disciplino kanoniziramo
    # na osnovni šport: "tek 60m ♂"/"tek 60m ♀"/"tek 60m M"/"tek 60m Ž" -> "tek 60m",
    # da se par iz baze ne podvaja in "tek 60m" ostane vedno 1.
    base_order = ["tek 60m", "tek 400m", "skok v daljino", "met vorteksa"]
    seen = set()
    uniq = []
    for d in disciplines:
        base = _brez_ikone(d.name)
        low = base.lower()
        canon = next((b for b in base_order if low.startswith(b)), None)
        key = canon if canon else low
        if not key or key in seen:
            continue
        seen.add(key)
        uniq.append(canon if canon else base)
    uniq.sort(key=lambda n: (base_order.index(n.lower())
                             if n.lower() in base_order else len(base_order)))
    disc_lines = "\n".join(f"{i + 1}. {n}" for i, n in enumerate(uniq))
    content_whole = (
        "*** NAVODILA — KAKO IZPOLNIŠ DATOTEKO ***\n"
        "1. Vsaka vrstica pomeni EN najboljši rezultat (rekord).\n"
        "2. »Disciplina« = ime discipline iz seznama spodaj (npr. tek 60m).\n"
        "3. »Leto« = leto rekorda (npr. 2026).\n"
        "4. »Ime Priimek« = IME + PRIIMEK učenca (npr. Tim Novak).\n"
        "5. »Šola« = ime šole (neobvezno, za pregled).\n"
        "6. »Razred« = 2.r ali 3.r in »Spol« = M ali Ž (tako sistem najde pravega učenca).\n"
        "7. »Rezultat« s DECIMALNO PIKO (npr. tek: 10.47; skok/met: 3.20).\n"
        "8. Stolpce ločuj z VEJICO. Datoteko shrani kot .csv in jo uvozi.\n\n"
        "Discipline:\n" + disc_lines + "\n\n"
        "Disciplina,Leto,Ime Priimek,Šola,Razred,Spol,Rezultat\n"
        "tek 60m,2026,Tim Novak,OŠ Žirovnica,2.r,M,10.47\n"
    )
    # UTF-8 BOM (\ufeff) na začetku, da Windows Excel/Notepad prepozna UTF-8
    # in NE prikaže š/ž/č/Ž/♀ kot čudne znake (drugače jih bere kot Windows-1250).
    return "\ufeff" + content_whole


def records_to_csv(records) -> str:
    """Izvoz rekordov v CSV (ločilo ','; decimalna PIKA; brez stolpca opombe)."""
    lines = ["Disciplina,Leto,Ime Priimek,Šola,Razred,Spol,Rezultat"]
    for r in records:
        dname = _brez_ikone(r.discipline.name) if r.discipline else ""
        ime = r.pupil_name or (f"{r.pupil.first_name} {r.pupil.last_name}" if r.pupil else "")
        sola = (r.school_name
                or (r.pupil.school.name if r.pupil and r.pupil.school else ""))
        razred = r.pupil_grade or ""
        spol = "Ž" if r.pupil_gender == "Ž" else ("M" if r.pupil_gender == "M" else "")
        cas = _float_lep(r.time)          # decimalna pika (10.47), ne vejica
        leto = r.date_recorded.strftime("%Y") if r.date_recorded else ""
        lines.append(",".join([dname, leto, ime, sola, razred, spol, cas]))
    # UTF-8 BOM (\ufeff) — za pravilen prikaz š/ž/č/Ž v Windows Excelu/Notepadu.
    return "\ufeff" + "\n".join(lines) + "\n"


def _float_lep(v):
    """Število lepo na ven: brez nepotrebnih ničel, z decimalno PIKO (10.47)."""
    if v is None:
        return ""
    try:
        f = float(v)
    except (TypeError, ValueError):
        return str(v)
    if f == int(f):
        return str(int(f))
    return str(f)


def get_active_schools() -> List[dict]:
    """Get list of active schools in dict format for API responses."""
    session = get_db_session()
    schools = session.query(School).filter(School.status == SchoolStatus.ACTIVE.value).all()
    return [
        {
            "id": s.id,
            "name": s.name,
            "email": s.email,
        }
        for s in schools
    ]


def get_active_disciplines() -> List[dict]:
    """Get list of disciplines that have historical events."""
    session = get_db_session()
    disciplines = session.query(Discipline).all()
    return [
        {
            "id": d.id,
            "name": d.name,
            "gender": d.gender,
            "applicable_grades": d.applicable_grades,
        }
        for d in disciplines
    ]


def get_applicable_disciplines_for_grade(grade: str) -> List[dict]:
    """Get disciplines applicable for a grade based on discipline records."""
    session = get_db_session()
    applicable = []
    grade_str = grade.strip()
    if grade_str not in ("2.r", "3.r"):
        return applicable
    
    disciplines = session.query(Discipline).all()
    for d in disciplines:
        # Simple check: if grade appears in applicable_grades string
        applicable_grades = d.applicable_grades.strip().split(",")
        if any(g.strip() == grade_str for g in applicable_grades):
            applicable.append({
                "id": d.id,
                "name": d.name,
                "gender": d.gender,
            })
    return applicable


def check_record_eligible(pupil_id: int, discipline_id: int, time: float) -> tuple:
    """
    Check if a new time is eligible to create a record.
    Returns (is_new_record, list_of_existing_records_that_tie_or_are_beaten)
    """
    session = get_db_session()
    # Get records for pupil in discipline
    records = session.query(Record).filter(
        Record.pupil_id == pupil_id,
        Record.discipline_id == discipline_id
    ).order_by(Record.date_recorded).all()
    
    # Find current best
    current_best = None
    for r in records:
        if current_best is None or r.time < current_best.time:
            current_best = r
    
    # Compare with new time
    new_beats_best = False
    new_records_needed = []
    
    if current_best:
        if time < current_best.time - 0.001:  # strictly better
            new_records_needed.append(current_best)
            new_beats_best = True
        elif abs(time - current_best.time) < 0.001:  # tie within tolerance
            new_records_needed.append(current_best)
    
    return new_beats_best, new_records_needed


def send_email(
    subject: str,
    sender: str,
    recipients: List[str],
    body: str,
    attachments: List[tuple] = None,
):
    """
    Send email via SMTP (STARTTLS), uporabi nastavitve iz app_config.
    Deluje s Proton Bridge (self-signed cert → brez verifikacije, kot reklama skripta).
    Vrne dict: {"status": "sent", ...} ob uspehu, drugače dvigne napako.
    """
    import smtplib
    import ssl
    from email.message import EmailMessage
    from app.settings import app_config

    if not recipients or len(recipients) == 0:
        raise ValueError("Ni prejemnikov.")

    if not app_config.smtp_user or not app_config.smtp_password:
        raise RuntimeError("SMTP uporabniško ime ali geslo ni nastavljeno (Nastavitve e-pošte).")

    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = sender
    msg["To"] = ", ".join(recipients)
    msg.set_content(body)

    for filename, content, mime in (attachments or []):
        maintype, _, subtype = (mime or "application/octet-stream").partition("/")
        # Text priloge morajo biti bytes (str + maintype pade v Python 3.13)
        if isinstance(content, str):
            content = content.encode("utf-8")
        msg.add_attachment(
            content,
            maintype=maintype or "application",
            subtype=subtype or "octet-stream",
            filename=filename,
        )

    # Proton Bridge (in nekateri lokalni strežniki) imajo self-signed cert
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE

    host = app_config.smtp_host or "127.0.0.1"
    port = app_config.smtp_port or 1025
    with smtplib.SMTP(host, port, timeout=60) as s:
        if app_config.smtp_tls:
            s.starttls(context=ctx)
        s.login(app_config.smtp_user, app_config.smtp_password)
        s.send_message(msg)

    print(f"EMAIL poslan: {sender} → {', '.join(recipients)} | {subject}")
    return {"status": "sent", "message": f"Poslano na {len(recipients)} naslovov."}


def generate_results_pdf(events, discipline_id=None, school_id=None):
    """
    Generate results PDF content.
    Returns HTML string that can be converted to PDF.
    """
    import datetime
    
    # Get related data
    session = get_db_session()
    
    # Events data
    event_rows = []
    for ev in events:
        pupil = session.query(Pupil).get(ev.pupil_id) if ev.pupil_id else None
        discipl = session.query(Discipline).get(ev.discipline_id) if ev.discipline_id else None
        
        pupil_name = f"{pupil.first_name} {pupil.last_name}" if pupil else "Unknown Pupil"
        disc_name = discipl.name if discipl else "Unknown Discipline"
        
        row = {
            "pupil": pupil_name,
            "discipline": disc_name,
            "time_seconds": f"{ev.time:.2f}",
            "position": ev.position,
            "notes": ev.notes or "",
        }
        event_rows.append(row)
    
    # Current date
    now = datetime.datetime.utcnow()
    
    # Generate HTML
    html = """
    <html>
    <head>
        <meta charset="UTF-8">
        <title>Tekmovanja Rezultati</title>
        <style>
            body { font-family: Arial, sans-serif; margin: 20px; }
            h1 { color: #2c3e50; }
            h2 { color: #3498db; }
            table { border-collapse: collapse; width: 100%; margin-top: 20px; }
            th, td { border: 1px solid #ddd; padding: 8px; text-align: left; }
            th { background-color: #f2f2f2; }
            tr:nth-child(even) { background-color: #f9f9f9; }
            .footer { margin-top: 40px; font-size: 0.9em; color: #666; }
        </style>
    </head>
    <body>
        <h1>Tekmovanja Rezultati</h1>
        <p><strong>Datum:</strong> {}</p>
        <p><strong>Odaril:</strong> Tekmovanja</p>
        
        <h2>Rezultati</h2>
        <table>
            <tr>
                <th>Pupil</th>
                <th>Discipline</th>
                <th>Dolžina / čas (s)</th>
                <th>Pozicija</th>
                <th>Opis</th>
            </tr>
        """.format(now.strftime("%Y-%m-%d %H:%M"))
    
    for row in event_rows:
        html += (
            f"<tr>\n"
            f"    <td>{row['pupil']}</td>\n"
            f"    <td>{row['discipline']}</td>\n"
            f"    <td>{row['time_seconds']}</td>\n"
            f"    <td>{row['position']}</td>\n"
            f"    <td>{row['notes']}</td>\n"
            f"</tr>\n"
        )
    
    html += "</table>\n"
    
    html += """
        <div class="footer">
            <p>Zarni izvedenje <br> Tekmovanja Primarni šola</p>
        </div>
    </body>
    </html>
    """.format(now.strftime("%Y-%m-%d %H:%M"))
    
    return html


# === PRAVI PDF (reportlab) ===

def _slovene_font():
    """Poišče UniCode TrueType pisavo (DejaVuSans — ima Š Ž Č in ♂ ♀).
    Najprej repo-vgrajena (static/fonts/DejaVuSans.ttf — deluje tudi na Windowsu),
    nato sistemski DejaVu, nazadnje Windows Arial. Vrne pot ali None."""
    import os
    from pathlib import Path
    repo_font = Path(__file__).resolve().parent.parent / "static" / "fonts" / "DejaVuSans.ttf"
    kandidati = [
        str(repo_font),
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSansCondensed.ttf",
        "C:/Windows/Fonts/arial.ttf",
    ]
    for k in kandidati:
        if os.path.exists(k):
            return k
    return None


def _reg_fonts():
    """Registrira in vrne ime UniCode pisave za PDF-je.
    Z DejaVuSans (ali na Windowsu Arial) so š/ž/č in ♂/♀ v PDF-jih pravilno
    prikazani; le če NI nobene UniCode TTF, pade na Helvetica (Latin-1)."""
    import os
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    f = _slovene_font()
    if not f:
        return "Helvetica"
    if "DejaVu" in os.path.basename(f) or "DejaVu" in f:
        name = "DejaVuSans"
    elif "arial" in os.path.basename(f).lower():
        name = "ArialUni"
    else:
        name = "UniFont"
    if name not in pdfmetrics.getRegisteredFontNames():
        try:
            pdfmetrics.registerFont(TTFont(name, f))
        except Exception:
            return "Helvetica"
    return name


def _cell_par(text, font, size=10):
    """Besedilo v Paragraph — znotraj celice se lepo zvije (imena/šole ne prelijejo)
    in uporabi pravi UniCode font (š/ž/č/♂/♀)."""
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.platypus import Paragraph
    st = ParagraphStyle("cellpar", fontName=font, fontSize=size,
                        leading=size * 1.3)
    return Paragraph(text if text is not None else "", st)


def results_pdf_bytes(events, title="Tekmovanja — rezultati", subtitle="Tekmovanje v atletiki za učence 2. in 3. razreda", schools=None, pupils=None, records=None, logo_path=None, slika_path=None, rekordi_title="SUPER STANKO", kraj_datum="Jesenice, 2. 10. 2025", sola_ime="OSNOVNA ŠOLA TONETA ČUFARJA JESENICE", rekordi_od_leta="2022", rekordi_logo=None, rekordi_vortex=None, rekordi_stadion=None, rekordi_teki=None):
    """PDF z rezultati (reportlab):
        1.  uvodna stran: šola + logotip/slika + ime tekmovanja + podnaslov + kraj/datum
            (po vzoru Rezultati 2025.docx),
        2.  rezultati po šolah (razvrstitev po točkah),
        3–10. vseh 8 skupin 2. razreda (4 discipline × M/Ž) na svojih straneh,
        11–18. vseh 8 skupin 3. razreda,
        19–20. rekordi (2.r, nato 3.r) — SUPER STANKO, po vzoru Rezultati 2025.docx
            (logotip + ilustracije, dve koloni Fantje/Punce, 'ime, šola — rezultat (leto)').
    """
    from io import BytesIO
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.units import cm
    from reportlab.lib import colors
    from reportlab.platypus import SimpleDocTemplate, BaseDocTemplate, PageTemplate, Frame, Paragraph, Spacer, Table, TableStyle, PageBreak
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle

    buf = BytesIO()

    def _footer(canvas, doc):
        # datum/kraj tekmovanja v nogi (footer) vsake strani
        if not kraj_datum:
            return
        canvas.saveState()
        canvas.setFont(font, 9)
        canvas.setFillColor(colors.HexColor("#888888"))
        canvas.drawCentredString(A4[0] / 2.0, 0.9 * cm, kraj_datum)
        canvas.restoreState()

    # OPOMBA: reportlab 5.1.0 ne sproži onPage ob SimpleDocTemplate -> uporabimo
    # BaseDocTemplate + izrecno PageTemplate (footer (kraj/datum) na vsaki strani).
    _frame = Frame(1.5 * cm, 1.5 * cm, A4[0] - 3 * cm, A4[1] - 3 * cm, id="stran")
    doc = BaseDocTemplate(buf, pagesize=A4, topMargin=1.5 * cm, bottomMargin=1.5 * cm,
                          leftMargin=1.5 * cm, rightMargin=1.5 * cm)
    doc.addPageTemplates([PageTemplate(id="stran", frames=[_frame], onPage=_footer)])

    def _sliki_flow(logo_p, slika_p, max_h=5 * cm, max_logo_w=5 * cm, max_slika_w=6.5 * cm):
        # Logotip in slika na prvi strani (poravnano na sredino, ohranjena razmerja).
        import os
        from reportlab.platypus import Image as RLImage
        from reportlab.lib.utils import ImageReader
        flow = []

        def _one(path, max_w):
            if not path or not os.path.exists(path):
                return None
            try:
                ir = ImageReader(path)
                iw, ih = ir.getSize()
                if iw <= 0 or ih <= 0:
                    return None
                scl = min(max_w / iw, max_h / ih)
                return RLImage(path, width=iw * scl, height=ih * scl)
            except Exception:
                return None

        l = _one(logo_p, max_logo_w)
        s = _one(slika_p, max_slika_w)
        if l is not None or s is not None:
            row = [l if l is not None else "", s if s is not None else ""]
            t = Table([row], colWidths=[max_logo_w, max_slika_w],
                      hAlign="CENTER")
            t.setStyle(TableStyle(
                [("ALIGN", (0, 0), (-1, -1), "CENTER"),
                 ("VALIGN", (0, 0), (-1, -1), "MIDDLE")]))
            flow.append(t)
            flow.append(Spacer(1, 0.5 * cm))
        return flow

    styles = getSampleStyleSheet()
    font = _reg_fonts()
    styles["Title"].fontName = font
    styles["Heading2"].fontName = font
    styles["Normal"].fontName = font

    def _tab(data, sirine):
        t = Table(data, repeatRows=1, colWidths=sirine)
        t.setStyle(TableStyle([
            ("FONTNAME", (0, 0), (-1, 0), font),
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2c3e50")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f2f2f2")]),
            ("FONTSIZE", (0, 0), (-1, -1), 9),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ]))
        return t

    def _center(tekst, st=styles["Heading2"]):
        from copy import copy
        cz = copy(st)
        cz.alignment = 1  # center
        return Paragraph(tekst, cz)

    import os as _os
    from reportlab.lib.utils import ImageReader
    from reportlab.platypus import Image as RLImage

    def _im(path, max_w, max_h):
        if not path or not _os.path.exists(path):
            return None
        try:
            ir = ImageReader(path)
            iw, ih = ir.getSize()
            if iw <= 0 or ih <= 0:
                return None
            sc = min(max_w / iw, max_h / ih)
            return RLImage(path, width=iw * sc, height=ih * sc)
        except Exception:
            return None

    def spol_ime(s):
        return "fantje" if s == "M" else "dekleta"

    schools = schools or []
    pupils = pupils or []
    records = records or []

    # ── SKUPINE: točno 16 (4 športi × 2.r fantje/punce + 3.r fantje/punce) ──
    # Discipline v bazi poimenujemo na KANONIČNI šport (odstranimo razred/spol iz
    # imena), da se ista disciplina ne podvoji na več strani. Skupina =
    # (kanonični šport, razred, spol); vrstni red: najprej 2.r fantje (vsi športi),
    # 2.r punce, 3.r fantje, 3.r punce. Tako je PDF vedno 20 strani (uvodna + šole
    # + 16 skupin + rekordi 2.r + rekordi 3.r).
    import re as _re2
    from app.database import DBSession as _db
    from app.models import Discipline as _Disc, StartList as _SL
    from app.settings import app_config as _cfg

    def _norm_sport(ime):
        n = (ime or "").lower().replace("♀", "").replace("♂", "")
        n = _re2.sub(r"[.,;:()\"'\-]+", " ", n)
        n = _re2.sub(r"\b(2|3)\s*\.?\s*r\b", " ", n)              # 2.r, 3.r, 2r, 3r
        n = _re2.sub(r"\b(drugi|tretji|razred|fantj\w*|punc\w*|dekl\w*|dečk\w*|fantič\w*)\b", " ", n)
        n = _re2.sub(r"\b(m|ž|z)\b", " ", n)                      # samostojni spol
        n = _re2.sub(r"(\d)\s*m\b", r"\1m", n)                    # "60 m" -> "60m"
        n = _re2.sub(r"\s+", " ", n).strip()
        return n

    # Kanonični športi = preslikava imen disciplin (VARIANTE, npr. »tek na 60 m«,
    # »skok v daljino fantje 2.r«, se združijo v 4 standardne). Skupin je VEDNO
    # 4 športi × 2 razreda × 2 spola = 16 (kombinacije so fiksne spodaj).
    def _kanon_za(ime):
        n = _norm_sport(ime)
        if "60m" in n:
            return "tek 60m"
        if "400m" in n:
            return "tek 400m"
        if "skok" in n or "daljino" in n:
            return "skok v daljino"
        if "vorteksa" in n:
            return "met vorteksa"
        return n

    _disci = _db.query(_Disc).all()
    # kanonični šport = normalizirano ime; disciplina je izvorno za prikaz
    sport_disc = {}      # kanon_norm_ime -> {discipline_id}
    first_name = {}      # kanon_norm_ime -> lepo ime za naslov
    for _d in _disci:
        if _d.id is None:
            continue
        sn = _kanon_za(_d.name or "")
        if not sn:
            continue
        sport_disc.setdefault(sn, set()).add(_d.id)
        first_name.setdefault(sn, (_d.name or "").replace("♀", "").replace("♂", "").strip())
    _sporti = sorted(sport_disc.keys())   # abecedno; stabilen vrstni red

    # Prijavljeni učenci v štartnih listah in iz Pupil.disciplines (ID-ji).
    _start_listi = _db.query(_SL).all()
    prijav = {}   # discipline_id -> {pupil_id: pupil}
    for sl in _start_listi:
        if sl.discipline_id is None:
            continue
        m = prijav.setdefault(sl.discipline_id, {})
        for p in sl.pupils:
            m[p.id] = p
    disc_of_pupil = {}   # pupil_id -> set(str-did)
    for p in pupils:
        vp = _re2.split(r"[,;\s]+", (p.disciplines or "").strip())
        ids = {v for v in vp if v.isdigit()}
        if ids:
            disc_of_pupil[p.id] = ids

    # Rezultati po disciplini
    ev_by_disc = {}
    for ev in events:
        if ev.discipline_id is not None:
            ev_by_disc.setdefault(ev.discipline_id, []).append(ev)

    _raz_key = {"2.r": 0, "3.r": 1}
    _spol_key = {"M": 0, "Ž": 1}

    # VEDNO 16 skupin (4 športi × 2 razreda × 2 spola) — kombinacije so fiksne;
    # tudi če v bazi ni podatkov za kombinacijo, se stran izriše z opombo.
    # Vrstni red: 2.r fantje ×4 športi → 2.r punce ×4 → 3.r fantje ×4 → 3.r punce ×4.
    skupine = []   # [(kanon_ime, razred, spol), ...]
    for raz in ("2.r", "3.r"):
        for spol in ("M", "Ž"):
            for sn in _sporti:
                skupine.append((sn, raz, spol))
    skupine.sort(key=lambda g: (_raz_key.get(g[1], 9), _spol_key.get(g[2], 9),
                                _norm_sport(g[0]), g[0]))
    _skupine_ids = set()
    for _s in _sporti:
        _skupine_ids |= set(sport_disc.get(_s, set()))
    # evente omejimo na discipline, ki spadajo pod kakšen šport
    events = [ev for ev in events
              if ev.discipline and ev.discipline_id in _skupine_ids]

    def _disc_ime(ev, did, prefix="Disciplina ID", kanon_ime=None):
        # ime za naslov skupine = kanonični šport (brez spola/razreda)
        if kanon_ime:
            return kanon_ime
        if ev is not None and ev.discipline:
            ime = ev.discipline.name
        else:
            ime = next((d.name for d in _disci if getattr(d, "id", None) == did),
                       f"{prefix} {did}")
        return (ime or "").replace("♀", "").replace("♂", "").strip()

    # Prijavljeni učenci po skupini (kanonični šport × razred × spol) — iz štartnih
    # list IN iz Pupil.disciplines (ID-ji); prikažejo se na PDF TUDI če še nimajo
    # rezultata (celotna tabela). Učenec, vpisan v disciplino a ne v štartni listi,
    # zato ne sme manjkati.
    prijavljeni = {}   # (kanon, raz, spol) -> {pupil_id: pupil}
    for (kn, _raz, _spol) in skupine:
        m = {}
        _dids = sport_disc.get(kn, set())
        # 1) iz štartnih list
        for did in _dids:
            for pid, p in prijav.get(did, {}).items():
                if (getattr(p, "grade", None) or "") == _raz \
                        and (getattr(p, "gender", None) or "") == _spol:
                    m[pid] = p
        # 2) iz Pupil.disciplines (učenci, vpisani v šport, tudi če niso v štartni listi)
        for p in pupils:
            if (getattr(p, "grade", None) or "") != _raz \
                    or (getattr(p, "gender", None) or "") != _spol:
                continue
            ids = disc_of_pupil.get(p.id, set())
            if ids and any(str(d) in ids for d in _dids):
                m[p.id] = p
        prijavljeni[(kn, _raz, _spol)] = m

    elems = []

    # ── 1. UVODNA STRAN ────────────────────────────────────────────
    # zgornji pas: logotip levo zgoraj + ime šole (manjši font) zraven
    logo_img = _im(logo_path, 2.5 * cm, 3.6 * cm)
    ime_sola = Paragraph(sola_ime.rstrip(),
                         ParagraphStyle("cov_sola", fontName=font, fontSize=13,
                                        leading=16, textColor=colors.HexColor("#1F3864"),
                                        alignment=0))
    nav = Table([[logo_img if logo_img else "", ime_sola]],
                colWidths=[3.3 * cm, 11.0 * cm], hAlign="LEFT")
    nav.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("ALIGN", (0, 0), (-1, -1), "LEFT"),
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 0),
        ("TOPPADDING", (0, 0), (-1, -1), 0),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
    ]))
    elems.append(nav)
    elems.append(Spacer(1, 0.7 * cm))
    # naslov na sredini
    elems.append(Paragraph(title,
        ParagraphStyle("cov_t", fontName=font, fontSize=34, leading=40,
                       textColor=colors.black, alignment=1)))
    # 2 prazni vrstici (za naslovom)
    elems.append(Spacer(1, 1.0 * cm))
    elems.append(Spacer(1, 1.0 * cm))
    # fotografija na sredini
    foto = _im(slika_path, 10.0 * cm, 9.0 * cm)
    if foto:
        elems.append(Spacer(1, 0.3 * cm))
        elems.append(foto)
    # ena prazna vrstica
    elems.append(Spacer(1, 0.6 * cm))
    # podnaslov na sredini (datum je v footerju)
    if subtitle:
        elems.append(Paragraph(subtitle,
            ParagraphStyle("cov_s", fontName=font, fontSize=20, leading=24,
                           textColor=colors.HexColor("#262626"), alignment=1)))
    elems.append(PageBreak())

    # ── 2. REZULTATI PO ŠOLAH (po točkah) ───────────────────────────
    from app.services import points_for_position
    pts = {}
    seen = set()   # (pupil, discipline) — vsak učenec 1× (najboljši poskus), ne vsi 3
    for ev in events:
        if not ev.pupil or not ev.pupil.school:
            continue
        key = (ev.pupil_id, ev.discipline_id)
        if key in seen:
            continue
        seen.add(key)
        sid = ev.pupil.school.id
        row = pts.setdefault(sid, {"school_name": ev.pupil.school.name, "points": 0})
        row["points"] += points_for_position(ev.position if ev.position else 0)
    # Vse šole v tabeli (tudi tiste brez točk) — po točkah, nato abecedno
    for s in schools:
        pts.setdefault(s.id, {"school_name": s.name, "points": 0})
    elems.append(Paragraph("Rezultati po šolah", styles["Heading2"]))
    elems.append(Paragraph("Razvrstitev po seštevku točk (1. mesto = 15 točk, 2. = 12, …, 12. = 1).",
                           styles["Normal"]))
    elems.append(Spacer(1, 0.3 * cm))
    vrstice = [[_cell_par("Mesto", font, size=9),
                _cell_par("Šola", font, size=9),
                _cell_par("Točke", font, size=9)]]
    for i, row in enumerate(sorted(pts.values(), key=lambda x: (-x["points"], x["school_name"])), 1):
        vrstice.append([_cell_par(str(i) + ".", font, size=9),
                        _cell_par(row["school_name"], font, size=9),
                        _cell_par(str(row["points"]), font, size=9)])
    elems.append(_tab(vrstice, [2.2 * cm, 10.0 * cm, 2.6 * cm]))
    elems.append(PageBreak())

    # ── 3–18. REZULTATI PO SKUPINAH (16 skupin, ena stran na skupino) ──
    for kanon, raz, spol in skupine:
        ime = kanon or "—"
        from app.models import disciplina_smer as _dsmer
        smer = _dsmer(ime)
        dids = sport_disc.get(kanon, set())
        multi = (smer == "higher")   # met vorteksa in skok v daljino: 3 poskusi
        # združimo poskuse po učencu (met/skok ima lahko več eventov = poskusov)
        rez = {}
        for ev in events:
            if ev.discipline_id in dids and ev.pupil \
                    and ev.pupil.grade == raz and ev.pupil.gender == spol:
                rez.setdefault(ev.pupil_id, []).append(ev)
        _prijav = prijavljeni.get((kanon, raz, spol), {})
        ucenci = []
        for pid, evs in rez.items():
            # UREJEN seznam poskusov [najboljši, drugi, tretji] (po smeri)
            series = sorted(evs, key=lambda e: e.time, reverse=(smer == "higher"))
            ucenci.append((pid, series[0].pupil, series))
        for pid, p in _prijav.items():
            if pid not in rez:
                ucenci.append((pid, p, None))
        # sortiraj: primerjava poskusov — najprej NAJBOLJŠI, ob izenačenem drugi,
        # nato tretji (upošteva se najboljši rezultat; če izenačen, drugi itd.)
        def _sort(k):
            pid, p, series = k
            if not series:
                return (1, 0)
            return (0,) + (tuple(-e.time for e in series) if smer == "higher"
                           else tuple(e.time for e in series))
        ucenci.sort(key=_sort)
        elems.append(Paragraph(f"{ime} — {spol_ime(spol)}, {raz}", styles["Heading2"]))
        if not ucenci:
            elems.append(Spacer(1, 0.3 * cm))
            elems.append(Paragraph("Ni nastopajočih niti rezultatov za to skupino.", styles["Normal"]))
            elems.append(PageBreak())
            continue
        elems.append(Spacer(1, 0.2 * cm))
        def _fmt(t):
            return cas_lepo(t, ime)
        if multi:
            data = [[_cell_par("Mesto", font, size=9),
                     _cell_par("Učenec", font, size=9),
                     _cell_par("Šola", font, size=9),
                     _cell_par("1.", font, size=9),
                     _cell_par("2.", font, size=9),
                     _cell_par("3.", font, size=9),
                     _cell_par("Opombe", font, size=9)]]
            widths = [1.3 * cm, 3.5 * cm, 4.0 * cm, 2.1 * cm, 2.1 * cm, 2.1 * cm, 2.4 * cm]
        else:
            data = [[_cell_par("Mesto", font, size=9),
                     _cell_par("Učenec", font, size=9),
                     _cell_par("Šola", font, size=9),
                     _cell_par("Čas", font, size=9),
                     _cell_par("Opombe", font, size=9)]]
            widths = [1.6 * cm, 4.6 * cm, 4.6 * cm, 3.0 * cm, 2.4 * cm]
        for i, (pid, p, series) in enumerate(ucenci, 1):
            if series:
                prikaz_mesta = str(i) + "."
                opombe = (series[0].notes or "") or ""
            else:
                prikaz_mesta = "—"
                opombe = ""
            row = [_cell_par(prikaz_mesta, font, size=9),
                   _cell_par(f"{p.first_name} {p.last_name}" if p else "—", font, size=9),
                   _cell_par((p.school.name if p and p.school else "") or "—", font, size=9)]
            if multi:
                for k in range(3):
                    tv = series[k].time if (series and k < len(series)) else None
                    row.append(_cell_par(_fmt(tv) if tv is not None else "-", font, size=9))
            else:
                row.append(_cell_par(_fmt(series[0].time) if series else "-", font, size=9))
            row.append(_cell_par(opombe, font, size=9))
            data.append(row)
        elems.append(_tab(data, widths))
        elems.append(PageBreak())

    # ── REKORDI (2.r, nato 3.r) — po vzoru Rezultati 2025.docx ──────────
    from app.models import disciplina_smer as _disc_smer

    def _rim(r):
        ime = (r.discipline.name if r.discipline else f"ID {r.discipline_id}")
        return ime.replace("♀", "").replace("♂", "").strip()

    # docx vrstni red disciplin: met vorteksa, skok v daljino, tek 60m, tek 400m
    _docx_red = {"met vorteksa": 0, "skok v daljino": 1, "tek 60m": 2, "tek 400m": 3}

    def _disc_po_docx(ime):
        n = (ime or "").replace("♀", "").replace("♂", "").strip().lower()
        return _docx_red.get(n, 99)

    # ilustracija discipline (nastavljivo v Nastavitvah)
    def _slika_za_disciplino(ime):
        n = (ime or "").replace("♀", "").replace("♂", "").strip().lower()
        return {"met vorteksa": rekordi_vortex,
                "skok v daljino": rekordi_logo,   # slika, shranjena kot "Rekordi logotip", je PRAVZAPRAV skok v daljino
                "tek 60m": rekordi_stadion,
                "tek 400m": rekordi_teki}.get(n)

    def _rek_vrednost(r, ime_d):
        """'28,50 m (2024)' ali '1:19.00 (2024)' — rezultat z letnico (po cas_lepo)."""
        if r is None or r.time is None:
            return None
        v = cas_lepo(r.time, ime_d)
        leto = f" ({r.date_recorded.year})" if r.date_recorded else ""
        return f"{v}{leto}"

    def _rek_ime(r):
        if r is None:
            return "—"
        return r.pupil_name or (f"{r.pupil.first_name} {r.pupil.last_name}" if r.pupil else "—")

    def _rek_sola(r):
        if r is None:
            return "—"
        return r.school_name or (r.pupil.school.name if r.pupil and r.pupil.school else "—")

    for raz in ("2.r", "3.r"):
        # naslov + podnaslov (kot v Rezultati 2025.docx) — brez slik zgoraj;
        # vse slike so lepo v PRVEM STOLPCU tabele spodaj.
        elems.append(_center(rekordi_title, styles["Title"]))
        elems.append(_center(f"(naj rezultati od leta {rekordi_od_leta} – {raz.replace('.r', '.')} razred)",
                             styles["Normal"]))
        elems.append(Spacer(1, 0.4 * cm))

        rek_raz = [r for r in records if getattr(r, "pupil_grade", None) == raz]
        # disciplina → SEZNAM vseh rekordov za vsak spol (M/Ž). Če imata rekord
        # DVA učenca (npr. deljeno mesto), se prikažeta OBA — ne le najboljši.
        by_disc = {}
        for r in rek_raz:
            ime_r = _rim(r)
            spol_r = (getattr(r, "pupil_gender", None)
                      or (r.pupil.gender if r.pupil else None)) or "?"
            by_disc.setdefault((ime_r, spol_r), []).append(r)
        for k, lst in by_disc.items():
            sm = _disc_smer(k[0])
            # najboljši prvi (za "lower" = najnižji čas, za "higher" = najvišji)
            lst.sort(key=lambda r: r.time if sm == "lower" else -r.time)
        disc_imena = sorted({k[0] for k in by_disc}, key=_disc_po_docx)

        if not disc_imena:
            elems.append(Paragraph("Ni še zabeleženih rekordov.", styles["Normal"]))
            elems.append(PageBreak())
            continue

        # dve koloni (Fantje | Punce), ilustracija discipline v prvem stolpcu
        data = [[_cell_par("", font, size=9),
                 _cell_par("Disciplina", font, size=9),
                 _cell_par("Fantje", font, size=9),
                 _cell_par("Punce", font, size=9)]]
        for ime_d in disc_imena:
            # slika discipline lepo v PRVEM STOLPCU tabele (znotraj celice)
            img_d = _im(_slika_za_disciplino(ime_d), 1.4 * cm, 1.3 * cm)
            cel_slika = img_d if img_d is not None else _cell_par("", font, size=9)
            def _celica(rek_list):
                # več rekordov v eni celici (vsak na svoji vrstici) — disciplina 1×
                if not rek_list:
                    return _cell_par("—", font, size=9)
                vrstice = []
                for r in rek_list:
                    v = _rek_vrednost(r, ime_d)
                    if v is not None:
                        vrstice.append(f"{_rek_ime(r)}, {_rek_sola(r)} — {v}")
                if not vrstice:
                    return _cell_par("—", font, size=9)
                return _cell_par("<br/>".join(vrstice), font, size=9)
            data.append([cel_slika,
                         _cell_par(ime_d, font, size=9),
                         _celica(by_disc.get((ime_d, "M"), [])),
                         _celica(by_disc.get((ime_d, "Ž"), []))])
        t_rek = Table(data, repeatRows=1,
                      colWidths=[1.8 * cm, 3.6 * cm, 5.2 * cm, 5.2 * cm])
        t_rek.setStyle(TableStyle([
            ("FONTNAME", (0, 0), (-1, 0), font),
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2c3e50")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f2f2f2")]),
            ("FONTSIZE", (0, 0), (-1, -1), 9),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ]))
        elems.append(t_rek)
        elems.append(PageBreak())

    doc.build(elems)
    return buf.getvalue()


def start_list_pdf_bytes(start_list, pupils, discipline_name, grade, kraj_datum=None):
    """Pravi PDF s štartno listo — brez glave s sliko/šolo.

    Vsebina: disciplina + razred + spol (naslov), datum tekmovanja (kraj, datum),
    tabela Št. | Učenec (♂/♀) | Šola | Rezultat (prazen prostor za vpis; met/skok 3 polja).
    """
    from io import BytesIO
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.units import cm
    from reportlab.platypus import SimpleDocTemplate

    buf = BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, topMargin=1.5 * cm, bottomMargin=1.5 * cm)
    elems = _start_list_elems(start_list, pupils, discipline_name, grade, kraj_datum=kraj_datum)
    doc.build(elems)
    return buf.getvalue()


def _start_list_elems(start_list, pupils, discipline_name, grade, kraj_datum=None):
    """Elementi (platypus) za ENU štartno listo — naslov + datum + tabela.

    Skupna gradnja za posamezen PDF in za »vse štartne liste v eni datoteki«
    (vsaka lista svoja stran prek PageBreak pri klicatelju).
    """
    from reportlab.lib.units import cm
    from reportlab.lib import colors
    from reportlab.platypus import Paragraph, Spacer, Table, TableStyle
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle

    styles = getSampleStyleSheet()
    font = _reg_fonts()
    for s in ("Title", "Heading2", "Normal"):
        styles[s].fontName = font

    elems = []

    # ── naslov: disciplina + spol + razred ─────────────────────
    # Spol liste (če je znan) dodamo kot ikono ♂/♀ za imenom discipline
    # (npr. 'tek 60m ♂ — 2.r razred').
    naslov = discipline_name or "—"
    spol_l = getattr(start_list, "gender", None) if start_list is not None else None
    if spol_l and not (("♂" in naslov) or ("♀" in naslov)):
        naslov = f"{naslov} {'♂' if str(spol_l).upper() == 'M' else '♀'}"
    elems.append(Paragraph(f"{naslov} — {grade} razred", styles["Title"]))
    # ── datum tekmovanja pod naslovom (poln datum, ne zgolj letnica) ──
    if not kraj_datum and start_list is not None and getattr(start_list, "event_date", None):
        ed = start_list.event_date
        kraj_datum = f"{ed.day}. {ed.month}. {ed.year}"
    if kraj_datum:
        elems.append(Paragraph(kraj_datum, ParagraphStyle(
            "sl_datum", fontName=font, fontSize=11, leading=14,
            alignment=1, textColor=colors.HexColor("#444444"))))
    elems.append(Spacer(1, 0.3 * cm))

    # met vorteksa (enota m) in skok v daljino (cm): 3 polja za vpis rezultata
    multi = (enota_za_disciplino(discipline_name) in ("m", "cm"))

    if multi:
        header = [_cell_par("Št.", font, size=10),
                  _cell_par("Učenec", font, size=10),
                  _cell_par("Šola", font, size=10),
                  _cell_par("1.", font, size=10),
                  _cell_par("2.", font, size=10),
                  _cell_par("3.", font, size=10)]
        n_cols = 6
    else:
        header = [_cell_par("Št.", font, size=10),
                  _cell_par("Učenec", font, size=10),
                  _cell_par("Šola", font, size=10),
                  _cell_par("Rezultat", font, size=10)]
        n_cols = 4
    data = [header]
    for i, pupil in enumerate(pupils, start=1):
        spol_ik = "♂" if (pupil.gender or "").upper() == "M" else "♀"
        row = [_cell_par(str(i), font, size=10),
               _cell_par(f"{spol_ik} {pupil.first_name} {pupil.last_name}", font, size=10),
               # Šola razširjena + Paragraph: "OŠ Josipa Vandota Kranjska Gora" se
               # zlomi znotraj celice in ne prelije čez rob.
               _cell_par(pupil.school.name if pupil.school else "", font, size=10)]
        row += [_cell_par("", font, size=10) for _ in range(n_cols - 3)]  # prazen prostor za vpis
        data.append(row)
    if len(data) == 1:
        row = [_cell_par("", font, size=10),
               _cell_par("Ni učencev na listi.", font, size=10),
               _cell_par("", font, size=10)]
        row += [_cell_par("", font, size=10) for _ in range(n_cols - 3)]
        data.append(row)

    widths = ([1.1 * cm, 5.5 * cm, 6.5 * cm] + [1.7 * cm] * (n_cols - 3)) if multi else [1.1 * cm, 6.5 * cm, 6.5 * cm, 2.9 * cm]
    t = Table(data, repeatRows=1, colWidths=widths)
    t.setStyle(TableStyle([
        ("FONTNAME", (0, 0), (-1, 0), font),
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2c3e50")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f2f2f2")]),
        ("FONTSIZE", (0, 0), (-1, -1), 10),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ]))
    elems.append(t)
    return elems


def vse_startne_liste_pdf_bytes(seznami, kraj_datum=None):
    """Vse štartne liste v ENI PDF datoteki — vsaka lista svoja stran (PageBreak).

    seznami: list of dicts z ključi: start_list (objekt), pupils, discipline_name, grade.
    """
    from io import BytesIO
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.units import cm
    from reportlab.platypus import SimpleDocTemplate, PageBreak

    buf = BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, topMargin=1.5 * cm, bottomMargin=1.5 * cm)
    elems = []
    for i, item in enumerate(seznami):
        elems.extend(_start_list_elems(
            item.get("start_list"), item.get("pupils") or [],
            item.get("discipline_name") or "—", item.get("grade") or "",
            kraj_datum=kraj_datum,
        ))
        if i < len(seznami) - 1:
            elems.append(PageBreak())
    doc.build(elems)
    return buf.getvalue()


def create_start_list(discipline_id: int, grade: str, event_date, pupil_ids: List[int]):
    """
    Create a start list entry and associate pupils.
    """
    from app.database import get_db_session
    from app.models import StartList
    from datetime import datetime
    
    session = get_db_session()
    
    # Validate grade
    from app.models import SchoolStatus
    if grade not in ("2.r", "3.r"):
        raise ValueError("Grade must be 2.r or 3.r")
    
    # Parse event_date (ISO format or string)
    from dateutil import parser
    try:
        event_dt = parser.parse(event_date).astimezone()
    except:
        # Try simple datetime
        from datetime import datetime
        if isinstance(event_date, str):
            event_dt = datetime.fromisoformat(event_date.replace('Z', '+00:00'))
        else:
            event_dt = datetime.utcnow()
    
    # Check pupils exist
    pupils = session.query(Pupil).filter(Pupil.id.in_(pupil_ids)).all()
    if len(pupils) != len(pupil_ids):
        # Some pupils not found
        existing_ids = {p.id for p in pupils}
        missing_ids = set(pupil_ids) - existing_ids
        return {"error": f"Pupils with IDs {missing_ids} not found"}, None
    
    # Create start list
    start_list = StartList(
        discipline_id=discipline_id,
        grade=grade,
        event_date=event_dt,
    )
    session.add(start_list)
    session.commit()
    
    return {"message": f"Start list created for discipline {discipline_id}, grade {grade} with {len(pupils)} pupils"}, start_list


def razpis_pdf_bytes(title="STANKOV MEMORIAL", podnaslov="Razpis za prijavo učencev 2. in 3. razreda", sola_ime="OSNOVNA ŠOLA TONETA ČUFARJA JESENICE", kraj_datum="Jesenice, 2. 10. 2025"):
    """Generira psevdo-razpis PDF (reportlab), ki se pripne k vabilom, dokler
    uporabnik na strani Nastavitve ne naloži lastnega PDF razpisa.

    Vrne bytes PDF-ja, ki ga lahko pošljemo kot prilogo (filename='razpis.pdf')."""
    from io import BytesIO
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.units import cm
    from reportlab.lib import colors
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle

    buf = BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4,
                            topMargin=2 * cm, bottomMargin=2 * cm,
                            leftMargin=2 * cm, rightMargin=2 * cm)
    font = _reg_fonts()
    styles = getSampleStyleSheet()
    styles["Title"].fontName = font
    styles["Heading2"].fontName = font
    styles["Normal"].fontName = font

    def _st(tekst, name="Normal", **kw):
        st = ParagraphStyle(name, fontName=font, fontSize=kw.get("fontSize", 11),
                            leading=kw.get("leading", 15),
                            alignment=kw.get("alignment", 0),
                            spaceAfter=kw.get("spaceAfter", 8))
        return Paragraph(tekst, st)

    elems = []
    # glava: ime šole (bela na temno modri) + naslov razpisa
    head = Paragraph(sola_ime.upper(),
                     ParagraphStyle("hd", fontName=font, fontSize=13, leading=16,
                                    textColor=colors.white, alignment=1,
                                    backColor=colors.HexColor("#1F3864")))
    from reportlab.platypus import Table, TableStyle as _TS
    t = Table([[head]], colWidths=[A4[0] - 4 * cm])
    t.setStyle(_TS([("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#1F3864")),
                    ("TOPPADDING", (0, 0), (-1, -1), 8),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 8)]))
    elems.append(t)
    elems.append(Spacer(1, 0.6 * cm))
    elems.append(_st(title, "t1", fontSize=24, leading=28, alignment=1, spaceAfter=6))
    elems.append(_st(podnaslov, "t2", fontSize=14, leading=20, alignment=1, spaceAfter=8, ))
    elems.append(_st(kraj_datum or "", "kd", fontSize=12, leading=16, alignment=1, spaceAfter=14))
    elems.append(Spacer(1, 0.4 * cm))
    besedilo = (
        "Spoštovani ravnatelj in organizatorji športa,\n\n"
        "vabimo vas, da prijavite svoje učence 2. in 3. razreda na šolsko atletsko "
        "tekmovanje. Tekmuje se v štirih disciplinah:\n\n"
        "• tek 60 m\n"
        "• tek 400 m\n"
        "• skok v daljino\n"
        "• met vorteksa\n\n"
        "Učenci se prijavijo v kategoriji po razredu (2. oz. 3. razred) in spolu. "
        "Rok ter podrobnejša navodila najdete v priloženem vabilu in na strani "
        "tekmovanja.\n\n"
        "Prosimo, da prijave izpolnite v priloženi predlogi in nam jo vrnete do "
        "navedenega roka.\n\n"
        "Lep pozdrav,\n"
        + (sola_ime or "Organizator tekmovanja")
    )
    elems.append(_st(besedilo))
    doc.build(elems)
    return buf.getvalue()

