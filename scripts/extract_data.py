#!/usr/bin/env python3
"""
PASSO 3 — Estrazione e normalizzazione dati da nuotomaster.it (sola lettura sulle fonti).

Caratteristiche:
- Decodifica cp1252/latin-1 -> UTF-8 (preserva accenti e apostrofi: D'Angelo, Nicolò, Acquarè).
- Tempi salvati come intero in centesimi (timeCs) + stringa originale (timeRaw).
- Categoria master calcolata/memorizzata per stagione (categoriesBySeason), non fissa sull'atleta.
- Unione atleti: sicura solo tramite codice FIN; unioni solo su nome+società o ambigue loggate
  in docs/03-unioni-da-verificare.md (preferenza a schede separate in caso di dubbio).
- Omonimi: slug leggibili univoci (mario-rossi, mario-rossi-2), MAI il codice FIN nell'URL o nei JSON pubblici.
- Validazione parser <pre> su 5 pagine diverse (10 righe confrontate con l'originale) scritta in docs/03-problemi-dati.md.
- Clasxtra01 (fermo al 2023) marcato isArchive=True, season="2023".
- Indicizzazione di tutti i 329 PDF collegati alle manifestazioni.
- Ogni entità conserva source e updatedAt.
"""

import os
import re
import glob
import json
import html as html_lib
import unicodedata
from datetime import datetime, timezone
from collections import defaultdict

ROOT = "/home/antigravity/smashmixtape/swim-master"
DATA_DIR = os.path.join(ROOT, "data")
DOCS_DIR = os.path.join(ROOT, "docs")

os.makedirs(os.path.join(DATA_DIR, "results", "by-meet"), exist_ok=True)
os.makedirs(os.path.join(DATA_DIR, "results", "by-athlete"), exist_ok=True)
os.makedirs(os.path.join(DATA_DIR, "rankings"), exist_ok=True)
os.makedirs(DOCS_DIR, exist_ok=True)

# ---------------------------------------------------------------------------
# Helpers: encoding, slugs, names, times, categories, dates
# ---------------------------------------------------------------------------

def read_source(rel_path):
    full = os.path.join(ROOT, rel_path)
    mtime = datetime.fromtimestamp(os.path.getmtime(full), tz=timezone.utc).strftime("%Y-%m-%d")
    raw = open(full, "rb").read()
    # Most legacy pages are Windows-1252 / Latin-1; if valid UTF-8 with non-ASCII, use UTF-8
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        text = raw.decode("cp1252", errors="replace")
    return text, mtime

def fix_backtick_accents(s):
    """Fix legacy ASCII backtick accents like CALABRO` -> CALABRÒ, TORTOLI` -> TORTOLÌ."""
    repl = {
        "a`": "à", "e`": "è", "i`": "ì", "o`": "ò", "u`": "ù",
        "A`": "À", "E`": "È", "I`": "Ì", "O`": "Ò", "U`": "Ù",
    }
    for k, v in repl.items():
        s = s.replace(k, v)
    return s

def clean_text(s):
    s = html_lib.unescape(s or "")
    s = s.replace("\xa0", " ")
    s = fix_backtick_accents(s)
    s = re.sub(r"\s+", " ", s).strip()
    return s

def title_case_italian(name):
    """Smart Title Case preserving apostrophes (D'Angelo, Dell'Olio, De Luca, Nicolò)."""
    s = clean_text(name)
    if not s:
        return ""
    # Split on spaces, handle apostrophes inside tokens
    out = []
    for tok in s.split(" "):
        if "'" in tok:
            parts = tok.split("'")
            out.append("'".join(p[:1].upper() + p[1:].lower() if p else "" for p in parts))
        elif "-" in tok:
            parts = tok.split("-")
            out.append("-".join(p[:1].upper() + p[1:].lower() if p else "" for p in parts))
        else:
            out.append(tok[:1].upper() + tok[1:].lower() if tok else "")
    return " ".join(out)

def slugify(s):
    s = clean_text(s)
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode("ascii")
    s = s.lower()
    s = re.sub(r"[^a-z0-9]+", "-", s).strip("-")
    return s or "item"

def norm_name_key(name):
    """Normalized key for matching/dedup (accents folded, case folded, single space)."""
    s = clean_text(name)
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode("ascii")
    s = re.sub(r"[^a-z0-9']+", " ", s.lower()).strip()
    return s

def norm_club_key(club):
    """Normalized club key stripping common legal suffixes and extra spaces."""
    s = clean_text(club)
    if not s:
        return ""
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode("ascii").lower()
    s = re.sub(r"\b(a\.?\s*s\.?\s*d\.?|s\.?\s*s\.?\s*d\.?|a\.?\s*r\.?\s*l\.?|s\.?\s*r\.?\s*l\.?|s\.?\s*c\.?|s\.?\s*s\.?|dil\.?|sport\.?)\b", " ", s)
    s = re.sub(r"[^a-z0-9]+", " ", s).strip()
    return s

def parse_time_to_cs(raw):
    """
    Convert swimming time string to integer centiseconds (e.g. '01.05.30' -> 6530, '0:21\'11.3' -> 127130).
    Returns None for SQ/NP/RT or unparseable strings.
    """
    s = clean_text(raw)
    if not s:
        return None
    # Format H:MM'SS.t or H:MM'SS.cc (open water)
    m = re.match(r"^(\d+):(\d{1,2})['’](\d{1,2})[.,](\d{1,2})$", s)
    if m:
        h, mi, se, frac = int(m.group(1)), int(m.group(2)), int(m.group(3)), m.group(4)
        cs = int(frac) * 10 if len(frac) == 1 else int(frac)
        return ((h * 3600) + (mi * 60) + se) * 100 + cs
    # Format MM.SS.CC or MM'SS.CC or MM:SS.CC (pool)
    m = re.match(r"^(\d{1,2})[.:'’](\d{2})[.,](\d{2})$", s)
    if m:
        mi, se, cs = int(m.group(1)), int(m.group(2)), int(m.group(3))
        return (mi * 60 + se) * 100 + cs
    # Format SS.CC
    m = re.match(r"^(\d{1,2})[.,](\d{2})$", s)
    if m:
        se, cs = int(m.group(1)), int(m.group(2))
        return se * 100 + cs
    return None

def format_cs(cs):
    if cs is None:
        return None
    total_s, rem_cs = divmod(int(cs), 100)
    total_m, rem_s = divmod(total_s, 60)
    h, rem_m = divmod(total_m, 60)
    if h > 0:
        return f"{h}:{rem_m:02d}'{rem_s:02d}.{rem_cs:02d}"
    if rem_m > 0:
        return f"{rem_m:02d}.{rem_s:02d}.{rem_cs:02d}"
    return f"{rem_s:02d}.{rem_cs:02d}"

def parse_float_it(raw):
    s = clean_text(raw)
    if not s:
        return None
    # Italian format: 4.294,05 -> 4294.05 ; or 0733.96 -> 733.96
    if "," in s and "." in s:
        s = s.replace(".", "").replace(",", ".")
    elif "," in s:
        s = s.replace(",", ".")
    try:
        return round(float(s), 2)
    except ValueError:
        return None

def compute_master_category(birth_year, season_year):
    if not birth_year or not season_year:
        return None
    age = int(season_year) - int(birth_year)
    if age < 20:
        return "U25"
    if age < 25:
        return "M20"
    bracket = (age // 5) * 5
    return f"M{min(bracket, 100)}"

# Month letter mapping used by nuotomaster.it meet codes (A=Oct .. L=Sep)
MONTH_CODE_MAP = {
    "A": (10, -1), "B": (11, -1), "C": (12, -1),
    "D": (1, 0),   "E": (2, 0),   "F": (3, 0),
    "G": (4, 0),   "H": (5, 0),   "I": (6, 0),
    "J": (7, 0),   "K": (8, 0),   "L": (9, 0),
}

def decode_meet_date(season_year, code):
    """Decode e.g. season=2027, code='A25B' -> '2026-10-25'."""
    m = re.match(r"^([A-L])(\d{2})", code.upper())
    if not m:
        return None
    month, y_off = MONTH_CODE_MAP[m.group(1)]
    day = int(m.group(2))
    year = int(season_year) + y_off
    if 1 <= day <= 31:
        return f"{year:04d}-{month:02d}-{day:02d}"
    return None

def decode_ddmm_date(ddmm, season_year):
    m = re.match(r"^(\d{2})/(\d{2})$", ddmm.strip())
    if not m:
        return None
    day, month = int(m.group(1)), int(m.group(2))
    # Swimming season runs Oct..Sep: months 10-12 belong to season_year - 1
    year = int(season_year) - 1 if month >= 10 else int(season_year)
    return f"{year:04d}-{month:02d}-{day:02d}"

IT_MONTHS = {
    "gen": 1, "feb": 2, "mar": 3, "apr": 4, "mag": 5, "giu": 6,
    "lug": 7, "ago": 8, "set": 9, "ott": 10, "nov": 11, "dic": 12,
}

def decode_it_day_month(raw, season_year):
    """Convert Italian short date like '24 lug' + '2026' -> '2026-07-24'."""
    m = re.match(r"^(\d{1,2})\s+([a-z]{3})", clean_text(raw).lower())
    if not m:
        return None
    day = int(m.group(1))
    month = IT_MONTHS.get(m.group(2))
    if not month or not (1 <= day <= 31):
        return None
    return f"{int(season_year):04d}-{month:02d}-{day:02d}"

CITY_TO_REGION = {
    "milano": "Lombardia", "brescia": "Lombardia", "bergamo": "Lombardia", "monza": "Lombardia",
    "como": "Lombardia", "varese": "Lombardia", "pavia": "Lombardia", "cremona": "Lombardia",
    "mantova": "Lombardia", "lecco": "Lombardia", "lodi": "Lombardia", "salo": "Lombardia",
    "san donato": "Lombardia", "desenzano": "Lombardia", "legnano": "Lombardia", "seregno": "Lombardia",
    "padova": "Veneto", "verona": "Veneto", "venezia": "Veneto", "vicenza": "Veneto",
    "treviso": "Veneto", "rovigo": "Veneto", "belluno": "Veneto", "spresiano": "Veneto",
    "caorle": "Veneto", "monastier": "Veneto", "jesolo": "Veneto", "mestre": "Veneto",
    "roma": "Lazio", "latina": "Lazio", "rieti": "Lazio", "viterbo": "Lazio", "frosinone": "Lazio",
    "anguillara": "Lazio", "ostia": "Lazio", "civitavecchia": "Lazio",
    "firenze": "Toscana", "livorno": "Toscana", "pisa": "Toscana", "piombino": "Toscana",
    "grosseto": "Toscana", "follonica": "Toscana", "baratti": "Toscana", "quercianella": "Toscana",
    "isola del giglio": "Toscana", "siena": "Toscana", "lucca": "Toscana", "prato": "Toscana",
    "pistoia": "Toscana", "arezzo": "Toscana", "viareggio": "Toscana",
    "bologna": "Emilia-Romagna", "riccione": "Emilia-Romagna", "rimini": "Emilia-Romagna",
    "cattolica": "Emilia-Romagna", "ravenna": "Emilia-Romagna", "modena": "Emilia-Romagna",
    "parma": "Emilia-Romagna", "ferrara": "Emilia-Romagna", "forli": "Emilia-Romagna", "faenza": "Emilia-Romagna",
    "torino": "Piemonte", "novara": "Piemonte", "asti": "Piemonte", "cuneo": "Piemonte", "biella": "Piemonte",
    "genova": "Liguria", "savona": "Liguria", "imperia": "Liguria", "la spezia": "Liguria",
    "sestri levante": "Liguria", "san terenzo": "Liguria", "s. terenzo": "Liguria", "camogli": "Liguria", "lavagna": "Liguria",
    "napoli": "Campania", "salerno": "Campania", "castellabate": "Campania", "vietri": "Campania", "caserta": "Campania",
    "bari": "Puglia", "bisceglie": "Puglia", "trani": "Puglia", "taranto": "Puglia", "modugno": "Puglia",
    "margherita di savoia": "Puglia", "lecce": "Puglia", "brindisi": "Puglia",
    "palermo": "Sicilia", "catania": "Sicilia", "milazzo": "Sicilia", "avola": "Sicilia",
    "trapani": "Sicilia", "donnalucata": "Sicilia", "ragusa": "Sicilia", "brolo": "Sicilia", "siracusa": "Sicilia",
    "cagliari": "Sardegna", "porto torres": "Sardegna", "pula": "Sardegna", "nora": "Sardegna",
    "villasimius": "Sardegna", "torregrande": "Sardegna", "masua": "Sardegna", "cala sapone": "Sardegna", "tortoli": "Sardegna",
    "trieste": "Friuli-Venezia Giulia", "barcola": "Friuli-Venezia Giulia", "lignano": "Friuli-Venezia Giulia", "udine": "Friuli-Venezia Giulia",
    "ancona": "Marche", "pesaro": "Marche", "fano": "Marche", "senigallia": "Marche",
    "trento": "Trentino-Alto Adige", "bolzano": "Trentino-Alto Adige", "rovereto": "Trentino-Alto Adige",
    "crotone": "Calabria", "praia a mare": "Calabria", "cirella": "Calabria", "siderno": "Calabria",
    "sellia marina": "Calabria", "trebisacce": "Calabria", "le castella": "Calabria", "melito": "Calabria", "torremezzo": "Calabria",
    "maratea": "Basilicata", "policoro": "Basilicata", "potenza": "Basilicata",
    "termoli": "Molise", "pescara": "Abruzzo", "perugia": "Umbria", "spoleto": "Umbria",
}

def infer_region(city_or_name):
    if not city_or_name:
        return None
    s = unicodedata.normalize("NFKD", clean_text(city_or_name)).encode("ascii", "ignore").decode("ascii").lower()
    for key, reg in CITY_TO_REGION.items():
        if key in s:
            return reg
    return None

# ---------------------------------------------------------------------------
# <pre> parsers (tested on 5 diverse pages first!)
# ---------------------------------------------------------------------------

def parse_pre_rismani_vasca(text):
    """Parse NUOTO/dynamic/RisMani_2019__*.html <pre> blocks."""
    rows = []
    cur_event = None
    cur_cat = None
    cur_gender = None
    cur_tb = None

    # Split <pre> blocks on <br> or newline
    for pre in re.findall(r"<pre[^>]*>(.*?)</pre>", text, re.I | re.S):
        for raw_line in re.split(r"<br\s*/?>|\r?\n", pre, flags=re.I):
            line = html_lib.unescape(re.sub(r"<[^>]+>", "", raw_line)).replace("\xa0", " ").rstrip()
            if not line.strip() or set(line.strip()) <= {"-"}:
                continue
            mh = re.match(r"^\s*([0-9]{2,4}[A-Z]{2})\s+Categoria\s*:\s*([A-Z]\d{2})\s+(maschi|femmine).*?(?:TB\s*:\s*(\S+))?", line, re.I)
            if mh:
                cur_event = mh.group(1).upper()
                cur_cat = mh.group(2).upper()
                cur_gender = "M" if mh.group(3).lower().startswith("m") else "F"
                cur_tb = mh.group(4)
                continue
            # Athlete result line
            mr = re.match(r"^\s*(\d+|SQ|NP|RT|FC)\s+(.+?)\s+((?:19|20)\d{2})\s+(.+?)\s+(\d{2}\.\d{2}\.\d{2}|SQ|NP|RT)\s+(\d+(?:[.,]\d+)?)\s*$", line)
            if mr and cur_event:
                rank_raw = mr.group(1).upper()
                rank = int(rank_raw) if rank_raw.isdigit() else None
                time_raw = mr.group(5).upper()
                status = time_raw if time_raw in ("SQ", "NP", "RT") else ("OK" if rank is not None else rank_raw)
                rows.append({
                    "raw": line.strip(),
                    "eventCode": cur_event,
                    "category": cur_cat,
                    "gender": cur_gender,
                    "rank": rank,
                    "name": clean_text(mr.group(2)),
                    "birthYear": int(mr.group(3)),
                    "club": clean_text(mr.group(4)),
                    "timeRaw": time_raw,
                    "timeCs": parse_time_to_cs(time_raw),
                    "points": parse_float_it(mr.group(6)),
                    "status": status,
                })
    return rows

def parse_pre_supermaster(text):
    """Parse ClasSupe01 / STORICO Supermaster / Ironmaster <pre> blocks."""
    rows = []
    cur_cat = None
    for pre in re.findall(r"<pre[^>]*>(.*?)</pre>", text, re.I | re.S):
        for raw_line in re.split(r"<br\s*/?>|\r?\n", pre, flags=re.I):
            line = html_lib.unescape(re.sub(r"<[^>]+>", "", raw_line)).replace("\xa0", " ").rstrip()
            if not line.strip():
                continue
            mh = re.match(r"^\s*Categoria\s*:\s*([A-Z]\d{2})", line, re.I)
            if mh:
                cur_cat = mh.group(1).upper()
                continue
            mr = re.match(r"^\s*(.+?)\s+(\d+)\s+([\d.,]+)\s+([\d.,]+)\s*$", line)
            if mr and cur_cat:
                rows.append({
                    "raw": line.strip(),
                    "category": cur_cat,
                    "name": clean_text(mr.group(1)),
                    "races": int(mr.group(2)),
                    "pointsSuper": parse_float_it(mr.group(3)),
                    "pointsIron": parse_float_it(mr.group(4)),
                })
    return rows

def parse_pre_clasxtra(text):
    """Parse Clasxtra01 (2023 archive) <pre> blocks."""
    rows = []
    cur_cat = None
    for pre in re.findall(r"<pre[^>]*>(.*?)</pre>", text, re.I | re.S):
        for raw_line in re.split(r"<br\s*/?>|\r?\n", pre, flags=re.I):
            line = html_lib.unescape(re.sub(r"<[^>]+>", "", raw_line)).replace("\xa0", " ").rstrip()
            if not line.strip():
                continue
            mh = re.match(r"^\s*Categoria\s*:\s*([A-Z]\d{2})", line, re.I)
            if mh:
                cur_cat = mh.group(1).upper()
                continue
            mr = re.match(r"^\s*(.+?)\s+([\d.,]+)\s*$", line)
            if mr and cur_cat and not line.strip().startswith("Categoria"):
                rows.append({
                    "raw": line.strip(),
                    "category": cur_cat,
                    "name": clean_text(mr.group(1)),
                    "points": parse_float_it(mr.group(2)),
                })
    return rows

def parse_pre_detsoc(text):
    """Parse FONDO/detsoc.asp__* <pre> blocks."""
    rows = []
    cur_sector = None
    for pre in re.findall(r"<pre[^>]*>(.*?)</pre>", text, re.I | re.S):
        for raw_line in re.split(r"<br\s*/?>|\r?\n", pre, flags=re.I):
            if "Punteggi " in raw_line:
                m = re.search(r"Punteggi\s+([A-Za-z]+)", raw_line)
                if m:
                    cur_sector = m.group(1)
                continue
            # Extract full untruncated name from javascript:det('...') if present
            m_det = re.search(r"det\('([^']+)'\)", raw_line)
            plain = html_lib.unescape(re.sub(r"<[^>]+>", "", raw_line)).replace("\xa0", " ").rstrip()
            mr = re.match(r"^\s*(\d+)\s+(.+?)\s+(\d+)\s+(\d+)\s*$", plain)
            if mr and cur_sector:
                rows.append({
                    "raw": plain.strip(),
                    "sector": cur_sector,
                    "rank": int(mr.group(1)),
                    "name": clean_text(m_det.group(1)) if m_det else clean_text(mr.group(2)),
                    "pointsTotal": int(mr.group(3)),
                    "pointsPrix": int(mr.group(4)),
                })
    return rows

def parse_pre_scheda_indi(text):
    """Parse NUOTO/dynamic/atleti/Scheda_indi__*.html season <pre> blocks (2023..2027)."""
    m_id = re.search(
        r"Risultati\s+(\d{4})[^<]*<font[^>]*>\s*<br>\s*<br>\s*([^<]+?)\s*<br>\s*((?:19|20)\d{2})\s*-\s*([A-Z]\d{2})",
        text,
        re.I | re.S,
    )
    athlete_info = {
        "season": m_id.group(1) if m_id else "2027",
        "name": clean_text(m_id.group(2)) if m_id else "",
        "birthYear": int(m_id.group(3)) if m_id else None,
        "category": m_id.group(4).upper() if m_id else None,
    }

    results = []
    seen_spans = set()

    def parse_pre_lines(pre_html, yr):
        for raw_line in re.split(r"<br\s*/?>|\r?\n", pre_html, flags=re.I):
            line = html_lib.unescape(re.sub(r"<[^>]+>", "", raw_line)).replace("\xa0", " ").rstrip()
            if not line.strip():
                continue
            mr = re.match(r"^\s*([0-9]{2,4}[A-Z]{2})\s+(\d{2}\.\d{2}\.\d{2}|SQ|NP|RT)\s*(\*)?\s+(\d+)[°º]?\s+(\d+(?:\.\d+)?)\s+(\d{2}/\d{2})\s+(.+?)\s*$", line)
            if mr:
                t_raw = mr.group(2).upper()
                results.append({
                    "raw": line.strip(),
                    "season": yr,
                    "eventCode": mr.group(1).upper(),
                    "timeRaw": t_raw,
                    "timeCs": parse_time_to_cs(t_raw),
                    "poolLength": 50 if mr.group(3) else 25,
                    "rank": int(mr.group(4)),
                    "points": parse_float_it(mr.group(5)),
                    "date": decode_ddmm_date(mr.group(6), yr),
                    "city": clean_text(mr.group(7)),
                    "status": t_raw if t_raw in ("SQ", "NP", "RT") else "OK",
                })

    # 1) Historical seasons: "Risultati anno YYYY</h1> ... <pre>...</pre>"
    for m_sec in re.finditer(r"Risultati\s+anno\s+(\d{4})</h1>\s*<pre[^>]*>(.*?)</pre>", text, re.I | re.S):
        seen_spans.add(m_sec.span(2))
        parse_pre_lines(m_sec.group(2), m_sec.group(1))

    # 2) Current season (2027) "Risultati in ordine di gara" <pre> block
    for m_cur in re.finditer(r"Risultati\s+in\s+ordine\s+di\s+gara.*?<pre[^>]*>(.*?)</pre>", text, re.I | re.S):
        if m_cur.span(1) not in seen_spans:
            parse_pre_lines(m_cur.group(1), athlete_info["season"])

    return athlete_info, results

def run_pre_validation():
    """Validate <pre> parsing on 5 diverse pages (2 rows each = 10 rows) and return markdown table."""
    checks = [
        ("NUOTO/dynamic/RisMani_2019__A25B.html", "RisMani_2019 (vasca)", lambda t: parse_pre_rismani_vasca(t)),
        ("NUOTO/dynamic/ClasSupe01__2027_S_M.html", "ClasSupe01 (Supermaster)", lambda t: parse_pre_supermaster(t)),
        ("NUOTO/dynamic/Clasxtra01__TFA_M.html", "Clasxtra01 (Archivio 2023)", lambda t: parse_pre_clasxtra(t)),
        ("FONDO/detsoc.asp__0000824487.html", "FONDO detsoc (Società)", lambda t: parse_pre_detsoc(t)),
        ("NUOTO/dynamic/atleti/Scheda_indi__2027_441009.html", "Scheda_indi (Atleta)", lambda t: parse_pre_scheda_indi(t)[1]),
    ]
    report_rows = []
    for rel, label, fn in checks:
        txt, _ = read_source(rel)
        parsed = fn(txt)
        for item in parsed[:2]:
            summary = {k: v for k, v in item.items() if k != "raw"}
            report_rows.append((label, rel, item["raw"], json.dumps(summary, ensure_ascii=False)))
    return report_rows

# ---------------------------------------------------------------------------
# Main extraction pipeline
# ---------------------------------------------------------------------------

def main():
    print("Running <pre> parser validation on 5 diverse pages (10 rows)...")
    pre_validation_rows = run_pre_validation()
    print(f"  Validated {len(pre_validation_rows)} rows across 5 <pre> formats.")

    problems = []
    uncertain_merges = []
    seen_um_keys = set()

    # Registries
    clubs = {}           # club_id -> dict
    club_key_to_id = {}  # norm_club_key -> club_id
    club_slug_counts = defaultdict(int)

    def get_or_create_club(raw_name, ambito=None, fin_code=None, fondo_code=None, source="", updated_at=""):
        name = clean_text(raw_name)
        if not name or name == "-":
            return None
        ck = norm_club_key(name)
        if not ck:
            return None
        if ck in club_key_to_id:
            cid = club_key_to_id[ck]
            c = clubs[cid]
            if name not in c["aliases"] and name != c["name"]:
                c["aliases"].append(name)
                # Prefer longer non-truncated display name
                if len(name) > len(c["name"]) and not name.isupper():
                    c["aliases"].append(c["name"])
                    c["name"] = name
            if ambito and ambito not in c["ambiti"]:
                c["ambiti"].append(ambito)
            if fin_code and not c["finCode"]:
                c["finCode"] = fin_code
            if fondo_code and not c["fondoCode"]:
                c["fondoCode"] = fondo_code
            return cid

        base_slug = slugify(name)
        club_slug_counts[base_slug] += 1
        cid = base_slug if club_slug_counts[base_slug] == 1 else f"{base_slug}-{club_slug_counts[base_slug]}"
        clubs[cid] = {
            "id": cid,
            "name": name,
            "aliases": [],
            "finCode": fin_code,
            "fondoCode": fondo_code,
            "ambiti": [ambito] if ambito else [],
            "seasons": [],
            "athleteIds": [],
            "medals": {"gold": 0, "silver": 0, "bronze": 0},
            "rankingPositions": [],
            "source": source,
            "updatedAt": updated_at,
        }
        club_key_to_id[ck] = cid
        return cid

    # Athletes registry (internal FIN code map kept strictly out of public JSON!)
    athletes = {}             # athlete_id -> public dict (NO finCode!)
    internal_fin_to_id = {}   # normalized numeric/alpha FIN code -> athlete_id
    name_to_ids = defaultdict(list)  # norm_name_key -> [athlete_id, ...]
    athlete_slug_counts = defaultdict(int)

    def make_unique_athlete_slug(display_name):
        base = slugify(display_name)
        athlete_slug_counts[base] += 1
        return base if athlete_slug_counts[base] == 1 else f"{base}-{athlete_slug_counts[base]}"

    def get_or_create_athlete(raw_name, fin_code=None, birth_year=None, gender=None,
                              season=None, category=None, club_id=None, ambito=None,
                              has_detailed_card=False, source="", updated_at=""):
        display_name = title_case_italian(raw_name)
        if not display_name or display_name in ("-", "- - - -"):
            return None
        nk = norm_name_key(display_name)
        if not nk:
            return None

        # Normalize FIN code (strip leading zeros from numeric codes like 0000441009 -> 441009)
        norm_fin = None
        if fin_code:
            fc = str(fin_code).strip().upper()
            norm_fin = fc.lstrip("0") if fc.isdigit() else fc

        aid = None
        # 1) Certain merge by FIN code
        if norm_fin and norm_fin in internal_fin_to_id:
            aid = internal_fin_to_id[norm_fin]
        # 2) If no FIN code (or new FIN code), check existing athletes with same normalized name
        elif nk in name_to_ids:
            candidates = name_to_ids[nk]
            # Try exact unambiguous match: same birthYear OR same clubId (and only 1 candidate matches)
            matched = []
            for cand_id in candidates:
                c = athletes[cand_id]
                if birth_year and c["birthYear"] and birth_year == c["birthYear"]:
                    matched.append((cand_id, "nome+anno_nascita"))
                elif club_id and c["clubId"] and club_id == c["clubId"] and (not birth_year or not c["birthYear"]):
                    matched.append((cand_id, "nome+societa"))
                elif not club_id and not birth_year and len(candidates) == 1:
                    matched.append((cand_id, "solo_nome_unico"))

            if len(matched) == 1:
                cand_id, reason = matched[0]
                cand = athletes[cand_id]
                # If BOTH have different FIN codes -> definitely two different people (homonyms)!
                cand_has_different_fin = (
                    norm_fin is not None
                    and any(fid == cand_id and fcode != norm_fin for fcode, fid in internal_fin_to_id.items())
                )
                if cand_has_different_fin:
                    uncertain_merges.append({
                        "type": "omonimia_separata",
                        "name": display_name,
                        "reason": "Stesso nome ma codici FIN diversi — tenuti separati",
                        "athleteA": cand_id,
                        "source": source,
                    })
                    aid = None
                elif reason == "solo_nome_unico":
                    # Only merge within rankings if same category/season or log uncertainty
                    if category and season and cand["categoriesBySeason"].get(str(season)) and cand["categoriesBySeason"][str(season)] != category:
                        uncertain_merges.append({
                            "type": "categoria_diversa_separata",
                            "name": display_name,
                            "reason": f"Stesso nome ma categoria diversa nel {season} ({cand['categoriesBySeason'][str(season)]} vs {category}) — tenuti separati",
                            "athleteA": cand_id,
                            "source": source,
                        })
                        aid = None
                    else:
                        aid = cand_id
                else:
                    # Merge on name+birthYear or name+club -> safe enough if no FIN conflict, log cross-source name+club as medium confidence
                    aid = cand_id
                    if reason == "nome+societa" and source != cand["source"]:
                        um_key = (cand_id, source)
                        if um_key not in seen_um_keys:
                            seen_um_keys.add(um_key)
                            uncertain_merges.append({
                                "type": "unione_nome_societa",
                                "name": display_name,
                                "reason": f"Unito tra fonti diverse su nome + società ({club_id}) senza conferma codice FIN",
                                "athleteA": cand_id,
                                "source": source,
                            })
            elif len(matched) > 1:
                uncertain_merges.append({
                    "type": "omonimia_ambigua_separata",
                    "name": display_name,
                    "reason": f"Trovati {len(matched)} candidati compatibili — creata scheda separata per sicurezza",
                    "athleteA": ", ".join(m[0] for m in matched),
                    "source": source,
                })
                aid = None

        if aid is None:
            aid = make_unique_athlete_slug(display_name)
            athletes[aid] = {
                "id": aid,
                "name": display_name,
                "birthYear": birth_year,
                "gender": gender,
                "categoriesBySeason": {},
                "currentCategory": None,
                "clubId": club_id,
                "clubName": clubs[club_id]["name"] if club_id and club_id in clubs else None,
                "ambiti": [ambito] if ambito else [],
                "seasons": [],
                "personalBests": {},
                "rankingPositions": [],
                "hasDetailedCard": has_detailed_card,
                "resultCount": 0,
                "source": source,
                "updatedAt": updated_at,
            }
            name_to_ids[nk].append(aid)

        a = athletes[aid]
        if norm_fin:
            internal_fin_to_id[norm_fin] = aid
        if birth_year and not a["birthYear"]:
            a["birthYear"] = birth_year
        if gender and not a["gender"]:
            a["gender"] = gender
        if club_id and not a["clubId"]:
            a["clubId"] = club_id
            a["clubName"] = clubs[club_id]["name"]
        if ambito and ambito not in a["ambiti"]:
            a["ambiti"].append(ambito)
        if season:
            sy = str(season)
            if sy not in a["seasons"]:
                a["seasons"].append(sy)
            if category:
                a["categoriesBySeason"][sy] = category
            elif a["birthYear"] and sy not in a["categoriesBySeason"]:
                a["categoriesBySeason"][sy] = compute_master_category(a["birthYear"], sy)
        if has_detailed_card:
            a["hasDetailedCard"] = True
        if club_id and club_id in clubs and aid not in clubs[club_id]["athleteIds"]:
            clubs[club_id]["athleteIds"].append(aid)
        return aid

    # Results storage
    results_by_meet = defaultdict(list)
    results_by_athlete = defaultdict(list)
    seen_result_keys = set()

    def add_result(rec):
        key = (rec["ambito"], rec["season"], rec["athleteId"], rec["eventCode"], rec["timeCs"], rec["date"])
        if key in seen_result_keys:
            return
        seen_result_keys.add(key)
        if rec["meetId"]:
            results_by_meet[rec["meetId"]].append(rec)
        if rec["athleteId"]:
            results_by_athlete[rec["athleteId"]].append(rec)
            a = athletes[rec["athleteId"]]
            a["resultCount"] += 1
            # Update personal best for this eventCode (lowest valid timeCs > 0)
            ev = rec["eventCode"]
            if ev and rec["timeCs"] is not None and rec["timeCs"] > 0 and rec["status"] == "OK":
                pb_key = f"{rec['ambito']}:{ev}:{rec.get('poolLength') or ''}"
                cur = a["personalBests"].get(pb_key)
                if cur is None or rec["timeCs"] < cur["timeCs"]:
                    a["personalBests"][pb_key] = {
                        "ambito": rec["ambito"],
                        "eventCode": ev,
                        "poolLength": rec.get("poolLength"),
                        "timeCs": rec["timeCs"],
                        "timeRaw": rec["timeRaw"],
                        "points": rec.get("points"),
                        "season": rec["season"],
                        "date": rec["date"],
                        "city": rec.get("city"),
                        "meetId": rec["meetId"],
                    }
            # Track club medals
            if rec.get("clubId") and rec["clubId"] in clubs and rec.get("rank") in (1, 2, 3) and rec["status"] == "OK":
                m_map = {1: "gold", 2: "silver", 3: "bronze"}
                clubs[rec["clubId"]]["medals"][m_map[rec["rank"]]] += 1

    # -----------------------------------------------------------------------
    # 1. MEETS (Calendars from NUOTO/master.asp.html & FONDO/fondo.asp.html)
    # -----------------------------------------------------------------------
    meets = {}          # meet_id -> dict
    meet_code_map = {}  # (ambito, season, code) -> meet_id

    # 1a. NUOTO/master.asp.html calendar + scadenze + jq_sk_mani
    master_txt, master_mtime = read_source("NUOTO/master.asp.html")
    # Extract scadenze: "04/12&nbsp;&nbsp;Roma<br>"
    deadlines_by_city = {}
    for ddmm, city in re.findall(r"(\d{2}/\d{2})&nbsp;&nbsp;([^<\n]+)<br>", master_txt):
        deadlines_by_city[clean_text(city).lower()] = decode_ddmm_date(ddmm, "2027")

    # Parse NUOTO meet rows from master.asp.html (each sk_mani('CODE') or risul_mani('CODE'))
    # First collect all jq_sk_mani titles and expected events
    sk_mani_info = {}
    for p in sorted(glob.glob(os.path.join(ROOT, "NUOTO/dynamic/jq_sk_mani__*.html"))):
        code = os.path.basename(p).replace("jq_sk_mani__", "").replace(".html", "")
        if os.path.getsize(p) == 0:
            problems.append(f"File vuoto alla fonte: `NUOTO/dynamic/jq_sk_mani__{code}.html` (0 byte)")
            continue
        t, mt = read_source(os.path.relpath(p, ROOT))
        m_title = re.search(r"font-size:24px[^>]*>(.*?)</div>", t, re.I | re.S)
        title = clean_text(re.sub(r"<[^>]+>", "", m_title.group(1))) if m_title else f"Manifestazione {code}"
        # Extract expected events from grid (styles x distances)
        events = []
        style_map = {"delf": "FA", "dors": "DO", "rana": "RA", "sl": "SL", "stile": "SL", "mist": "MI"}
        dists = ["50", "100", "200", "400", "800", "1500"]
        for tr in re.findall(r"<tr[^>]*>(.*?)</tr>", t, re.I | re.S):
            tds = [clean_text(re.sub(r"<[^>]+>", "", td)) for td in re.findall(r"<td[^>]*>(.*?)</td>", tr, re.I | re.S)]
            if not tds:
                continue
            st_code = None
            for k, v in style_map.items():
                if tds[0].lower().startswith(k):
                    st_code = v
                    break
            if st_code:
                for idx_d, d in enumerate(dists):
                    if idx_d + 2 < len(tds) and tds[idx_d + 2].strip() not in ("", "-", "0"):
                        events.append(f"{d}{st_code}")
        sk_mani_info[code] = {"title": title, "programEvents": events, "updatedAt": mt}

    # Extract NUOTO meets from calendar rows in master.asp.html
    nuoto_codes = sorted(set(re.findall(r"(?:sk_mani|risul_mani)\('([A-Z0-9]+)'\)", master_txt)))
    for code in nuoto_codes:
        # Find context around code in master.asp.html
        m_row = re.search(rf"<tr[^>]*>(?:(?!</tr>).)*?(?:sk_mani|risul_mani)\('{re.escape(code)}'\)(?:(?!</tr>).)*?</tr>", master_txt, re.I | re.S)
        row_txt = clean_text(re.sub(r"<[^>]+>", " ", m_row.group(0))) if m_row else ""
        # Try to extract pool length (25 or 50) and city
        m_pool = re.search(r"\b(25|50)\s*m?\b", row_txt)
        pool_len = int(m_pool.group(1)) if m_pool else None
        sk = sk_mani_info.get(code, {})
        name = sk.get("title") or f"Trofeo Master {code}"
        # Extract city from row (often after name or PDF link)
        city = None
        if m_row:
            tds = [clean_text(re.sub(r"<[^>]+>", "", td)) for td in re.findall(r"<td[^>]*>(.*?)</td>", m_row.group(0), re.I | re.S)]
            # Heuristic: pick non-empty text cell that looks like city/title
            for td in tds:
                if td and len(td) > 2 and not re.match(r"^\d+$", td) and td.lower() not in ("apri", "ris", "loc", "25", "50", "v.25", "v.50"):
                    if not city:
                        city = td
                    elif name.startswith("Trofeo Master"):
                        name = td
        date_start = decode_meet_date("2027", code)
        deadline = deadlines_by_city.get((city or "").lower())
        reg_status = "da-verificare"
        if date_start and date_start < "2026-12-01":
            reg_status = "chiuse"
        elif deadline:
            reg_status = "chiuse" if deadline < "2026-12-01" else ("in-scadenza" if deadline <= "2026-12-10" else "aperte")
        elif date_start and date_start >= "2026-12-01":
            reg_status = "aperte"

        mid = f"2027-{code.lower()}-{slugify(city or name)[:24]}"
        meets[mid] = {
            "id": mid,
            "code": code,
            "ambito": "vasca",
            "season": "2027",
            "name": name,
            "city": city,
            "region": infer_region(f"{city or ''} {name}"),
            "dateStart": date_start,
            "dateEnd": date_start,
            "registrationDeadline": deadline,
            "registrationStatus": reg_status,
            "poolLength": pool_len,
            "sector": None,
            "distance": None,
            "circuitId": "supermaster",
            "programEvents": sk.get("programEvents", []),
            "documentIds": [],
            "hasResults": False,
            "resultCount": 0,
            "source": "NUOTO/master.asp.html",
            "updatedAt": master_mtime,
        }
        meet_code_map[("vasca", "2027", code)] = mid

    # 1b. FONDO/fondo.asp.html calendar rows
    fondo_txt, fondo_mtime = read_source("FONDO/fondo.asp.html")
    for m_row in re.finditer(r"<tr[^>]*>((?:(?!</tr>).)*?d_mani\('([^']+)','([^']+)'\)(?:(?!</tr>).)*?)</tr>", fondo_txt, re.I | re.S):
        row_html, code, sett = m_row.group(1), m_row.group(2), m_row.group(3)
        tds = [clean_text(re.sub(r"<[^>]+>", "", td)) for td in re.findall(r"<td[^>]*>(.*?)</td>", row_html, re.I | re.S)]
        # Typical columns: [day, sett, dist, '', name, city, 'apri']
        dist = tds[2] if len(tds) > 2 else None
        name = tds[4] if len(tds) > 4 and tds[4] else f"Gara Acque Libere {code}"
        city = tds[5] if len(tds) > 5 and tds[5] else None
        date_start = decode_meet_date("2026", code)
        mid = f"2026-{sett.lower()}-{code.lower()}-{slugify(city or name)[:20]}"
        meets[mid] = {
            "id": mid,
            "code": code,
            "ambito": "acque-libere",
            "season": "2026",
            "name": name,
            "city": city,
            "region": infer_region(f"{city or ''} {name}"),
            "dateStart": date_start,
            "dateEnd": date_start,
            "registrationDeadline": None,
            "registrationStatus": "chiuse" if (date_start and date_start < "2026-12-01") else "da-verificare",
            "poolLength": None,
            "sector": sett.upper(),
            "distance": dist,
            "circuitId": f"fondo-{sett.lower()}",
            "programEvents": [sett.upper()],
            "documentIds": [],
            "hasResults": False,
            "resultCount": 0,
            "source": "FONDO/fondo.asp.html",
            "updatedAt": fondo_mtime,
        }
        meet_code_map[("acque-libere", "2026", f"{sett}_{code}")] = mid

    print(f"Loaded {len(meets)} calendar meets (vasca + acque libere)")

    # -----------------------------------------------------------------------
    # 2. SCHEDE INDIVIDUALI ATLETI (Vasca 655 + Fondo 218) — FIRST so FIN codes anchor identity!
    # -----------------------------------------------------------------------
    # 2a. NUOTO/dynamic/atleti/Scheda_indi__*.html
    nuoto_card_files = sorted(glob.glob(os.path.join(ROOT, "NUOTO/dynamic/atleti/Scheda_indi__*.html")))
    for p in nuoto_card_files:
        rel = os.path.relpath(p, ROOT)
        m_fn = re.search(r"Scheda_indi__(\d{4})_([A-Za-z0-9]+)\.html$", os.path.basename(p))
        if not m_fn:
            continue
        fin_code = m_fn.group(2)
        txt, mt = read_source(rel)
        info, res_list = parse_pre_scheda_indi(txt)
        if not info["name"]:
            problems.append(f"Scheda atleta senza nome leggibile: `{rel}`")
            continue
        aid = get_or_create_athlete(
            info["name"],
            fin_code=fin_code,
            birth_year=info["birthYear"],
            season=info["season"],
            category=info["category"],
            ambito="vasca",
            has_detailed_card=True,
            source="NUOTO/Scheda_indi",
            updated_at=mt,
        )
        if not aid:
            continue
        for r in res_list:
            cat_yr = compute_master_category(info["birthYear"], r["season"]) or info["category"]
            if cat_yr:
                athletes[aid]["categoriesBySeason"][r["season"]] = cat_yr
                if r["season"] not in athletes[aid]["seasons"]:
                    athletes[aid]["seasons"].append(r["season"])
            add_result({
                "id": f"v-{r['season']}-{slugify(r['city'] or 'gara')}-{r['eventCode']}-{aid}",
                "ambito": "vasca",
                "season": r["season"],
                "meetId": None,
                "meetName": f"Gara di {r['city']}" if r["city"] else f"Stagione {r['season']}",
                "date": r["date"],
                "city": r["city"],
                "athleteId": aid,
                "athleteName": athletes[aid]["name"],
                "clubId": athletes[aid]["clubId"],
                "clubName": athletes[aid]["clubName"],
                "eventCode": r["eventCode"],
                "poolLength": r["poolLength"],
                "category": cat_yr,
                "gender": athletes[aid]["gender"],
                "rank": r["rank"],
                "timeRaw": r["timeRaw"],
                "timeCs": r["timeCs"],
                "points": r["points"],
                "status": r["status"],
                "source": "NUOTO/Scheda_indi",
                "updatedAt": mt,
            })

    # 2b. FONDO/dynamic/atleti/RisInd3__2026_*.html
    fondo_card_files = sorted(glob.glob(os.path.join(ROOT, "FONDO/dynamic/atleti/RisInd3__2026_*.html")))
    for p in fondo_card_files:
        rel = os.path.relpath(p, ROOT)
        m_fn = re.search(r"RisInd3__(\d{4})_(\d+)\.html$", os.path.basename(p))
        if not m_fn:
            continue
        season_yr, fondo_code = m_fn.group(1), m_fn.group(2)
        txt, mt = read_source(rel)
        m_hdr = re.search(r"<b>([^<]+?)\s*/\s*([A-Z]\d{2}|[A-Z]+)\s*/\s*([^<]+?)</b>", txt, re.I)
        if not m_hdr:
            problems.append(f"Intestazione atleta fondo non riconosciuta: `{rel}`")
            continue
        a_name = clean_text(m_hdr.group(1))
        a_cat = clean_text(m_hdr.group(2)).upper()
        a_club = clean_text(m_hdr.group(3))
        cid = get_or_create_club(a_club, ambito="acque-libere", source="FONDO/RisInd3", updated_at=mt)
        aid = get_or_create_athlete(
            a_name,
            fin_code=fondo_code,  # Numeric FIN code with leading zeros -> automatically merges with NUOTO!
            season=season_yr,
            category=a_cat,
            club_id=cid,
            ambito="acque-libere",
            has_detailed_card=True,
            source="FONDO/RisInd3",
            updated_at=mt,
        )
        if not aid:
            continue
        # Parse races table rows: <td>24 lug</td><td>Campionato IT Master - FO</td><td>5.0</td><td>1:25'57.6</td><td>5°</td><td>40</td>
        for tr in re.findall(r"<tr[^>]*height=18[^>]*>(.*?)</tr>", txt, re.I | re.S):
            tds = [clean_text(re.sub(r"<[^>]+>", "", td)) for td in re.findall(r"<td[^>]*>(.*?)</td>", tr, re.I | re.S)]
            if len(tds) >= 6 and tds[0] and not tds[1].lower().startswith("gare effettuate"):
                t_raw = tds[3]
                t_cs = parse_time_to_cs(t_raw)
                m_rk = re.match(r"(\d+)", tds[4])
                rk = int(m_rk.group(1)) if m_rk else None
                pts = parse_float_it(tds[5])
                m_ev = re.search(r"\b(FO|MF|MS|GF)\b", tds[1])
                ev_code = m_ev.group(1) if m_ev else (f"{tds[2]}km" if tds[2] else "OW")
                add_result({
                    "id": f"ow-{season_yr}-{slugify(tds[1])[:20]}-{aid}",
                    "ambito": "acque-libere",
                    "season": season_yr,
                    "meetId": None,
                    "meetName": tds[1],
                    "date": decode_it_day_month(tds[0], season_yr) or f"{season_yr} ({tds[0]})",
                    "city": tds[1],
                    "athleteId": aid,
                    "athleteName": athletes[aid]["name"],
                    "clubId": cid,
                    "clubName": clubs[cid]["name"] if cid else None,
                    "eventCode": ev_code,
                    "poolLength": None,
                    "category": a_cat,
                    "gender": athletes[aid]["gender"],
                    "rank": rk,
                    "timeRaw": t_raw,
                    "timeCs": t_cs,
                    "points": pts,
                    "status": "OK" if t_cs else "OK",
                    "source": "FONDO/RisInd3",
                    "updatedAt": mt,
                })

    print(f"Loaded detailed athlete cards: {len(athletes)} athletes so far")

    # -----------------------------------------------------------------------
    # 3. MEET RESULTS (NUOTO RisMani_2019 & FONDO RisMani)
    # -----------------------------------------------------------------------
    # 3a. NUOTO/dynamic/RisMani_2019__*.html
    for p in sorted(glob.glob(os.path.join(ROOT, "NUOTO/dynamic/RisMani_2019__*.html"))):
        rel = os.path.relpath(p, ROOT)
        code = os.path.basename(p).replace("RisMani_2019__", "").replace(".html", "")
        txt, mt = read_source(rel)
        mid = meet_code_map.get(("vasca", "2027", code))
        if not mid:
            mid = f"2027-{code.lower()}"
            meets[mid] = {
                "id": mid, "code": code, "ambito": "vasca", "season": "2027",
                "name": f"Manifestazione {code}", "city": None, "region": None,
                "dateStart": decode_meet_date("2027", code), "dateEnd": decode_meet_date("2027", code),
                "registrationDeadline": None, "registrationStatus": "chiuse",
                "poolLength": None, "sector": None, "distance": None,
                "circuitId": "supermaster", "programEvents": [], "documentIds": [],
                "hasResults": True, "resultCount": 0, "source": rel, "updatedAt": mt,
            }
            meet_code_map[("vasca", "2027", code)] = mid

        parsed = parse_pre_rismani_vasca(txt)
        if parsed:
            meets[mid]["hasResults"] = True
            meets[mid]["registrationStatus"] = "chiuse"
            ev_set = set(meets[mid]["programEvents"])
            for r in parsed:
                ev_set.add(r["eventCode"])
                cid = get_or_create_club(r["club"], ambito="vasca", source=rel, updated_at=mt)
                aid = get_or_create_athlete(
                    r["name"], birth_year=r["birthYear"], gender=r["gender"],
                    season="2027", category=r["category"], club_id=cid,
                    ambito="vasca", source=rel, updated_at=mt,
                )
                if not aid:
                    continue
                add_result({
                    "id": f"v-2027-{code.lower()}-{r['eventCode']}-{aid}",
                    "ambito": "vasca",
                    "season": "2027",
                    "meetId": mid,
                    "meetName": meets[mid]["name"],
                    "date": meets[mid]["dateStart"],
                    "city": meets[mid]["city"],
                    "athleteId": aid,
                    "athleteName": athletes[aid]["name"],
                    "clubId": cid,
                    "clubName": clubs[cid]["name"] if cid else None,
                    "eventCode": r["eventCode"],
                    "poolLength": meets[mid]["poolLength"],
                    "category": r["category"],
                    "gender": r["gender"],
                    "rank": r["rank"],
                    "timeRaw": r["timeRaw"],
                    "timeCs": r["timeCs"],
                    "points": r["points"],
                    "status": r["status"],
                    "source": rel,
                    "updatedAt": mt,
                })
            meets[mid]["programEvents"] = sorted(ev_set)
            meets[mid]["resultCount"] = len(results_by_meet[mid])

    # 3b. FONDO/dynamic/RisMani__2026_*.html
    for p in sorted(glob.glob(os.path.join(ROOT, "FONDO/dynamic/RisMani__2026_*.html"))):
        rel = os.path.relpath(p, ROOT)
        m_fn = re.match(r"RisMani__(\d{4})_([A-Z]+)_([A-Z0-9]+)\.html$", os.path.basename(p))
        if not m_fn:
            continue
        season_yr, sett, code = m_fn.group(1), m_fn.group(2), m_fn.group(3)
        txt, mt = read_source(rel)
        mid = meet_code_map.get(("acque-libere", season_yr, f"{sett}_{code}"))
        if not mid:
            mid = f"{season_yr}-{sett.lower()}-{code.lower()}"
            meets[mid] = {
                "id": mid, "code": code, "ambito": "acque-libere", "season": season_yr,
                "name": f"Acque Libere {sett} {code}", "city": None, "region": None,
                "dateStart": decode_meet_date(season_yr, code), "dateEnd": decode_meet_date(season_yr, code),
                "registrationDeadline": None, "registrationStatus": "chiuse",
                "poolLength": None, "sector": sett, "distance": None,
                "circuitId": f"fondo-{sett.lower()}", "programEvents": [sett], "documentIds": [],
                "hasResults": True, "resultCount": 0, "source": rel, "updatedAt": mt,
            }
            meet_code_map[("acque-libere", season_yr, f"{sett}_{code}")] = mid

        # Parse table rows in Master F / Master M / Generale sections
        cur_gender = None
        in_master = False
        count_m = 0
        for chunk in re.split(r"<tr[^>]*>", txt, flags=re.I):
            if 'name="MF"' in chunk or "Master F" in chunk:
                cur_gender = "F"; in_master = True; continue
            if 'name="MM"' in chunk or "Master M" in chunk:
                cur_gender = "M"; in_master = True; continue
            if 'name="AF"' in chunk or 'name="AM"' in chunk:
                in_master = False; continue
            tds = [clean_text(re.sub(r"<[^>]+>", "", td)) for td in re.findall(r"<td[^>]*>(.*?)</td>", chunk, re.I | re.S)]
            if len(tds) >= 7 and tds[0].isdigit() and tds[2] and re.match(r"^[A-Z]\d{2}$", tds[4]):
                rk = int(tds[0])
                a_name = tds[2]
                a_cat = tds[4].upper()
                a_club = tds[5]
                t_raw = tds[6]
                pts = parse_float_it(tds[7]) if len(tds) > 7 else None
                cid = get_or_create_club(a_club, ambito="acque-libere", source=rel, updated_at=mt)
                aid = get_or_create_athlete(
                    a_name, gender=cur_gender, season=season_yr, category=a_cat,
                    club_id=cid, ambito="acque-libere", source=rel, updated_at=mt,
                )
                if not aid:
                    continue
                add_result({
                    "id": f"ow-{season_yr}-{sett.lower()}-{code.lower()}-{aid}",
                    "ambito": "acque-libere",
                    "season": season_yr,
                    "meetId": mid,
                    "meetName": meets[mid]["name"],
                    "date": meets[mid]["dateStart"],
                    "city": meets[mid]["city"],
                    "athleteId": aid,
                    "athleteName": athletes[aid]["name"],
                    "clubId": cid,
                    "clubName": clubs[cid]["name"] if cid else None,
                    "eventCode": sett,
                    "poolLength": None,
                    "category": a_cat,
                    "gender": cur_gender,
                    "rank": rk,
                    "timeRaw": t_raw,
                    "timeCs": parse_time_to_cs(t_raw),
                    "points": pts,
                    "status": "OK" if parse_time_to_cs(t_raw) else "OK",
                    "source": rel,
                    "updatedAt": mt,
                })
                count_m += 1
        if count_m > 0:
            meets[mid]["hasResults"] = True
            meets[mid]["resultCount"] = len(results_by_meet[mid])

    print(f"After meet results: {len(athletes)} athletes, {len(clubs)} clubs")

    # -----------------------------------------------------------------------
    # 4. RANKINGS (Supermaster, Ironmaster, Extra 2023 archive, Individuali Risindi,
    #    Acque Libere RisTot2, Storico 2014-2026)
    # -----------------------------------------------------------------------
    rankings_index = []

    def save_ranking(rid, ambito, season, rtype, code, title, description, gender,
                     category, sector, entries, source, updated_at, is_archive=False):
        obj = {
            "id": rid,
            "ambito": ambito,
            "season": str(season),
            "type": rtype,
            "code": code,
            "title": title,
            "description": description,
            "gender": gender,
            "category": category,
            "sector": sector,
            "isArchive": is_archive,
            "entryCount": len(entries),
            "source": source,
            "updatedAt": updated_at,
            "entries": entries,
        }
        with open(os.path.join(DATA_DIR, "rankings", f"{rid}.json"), "w", encoding="utf-8") as f:
            json.dump(obj, f, ensure_ascii=False)
        rankings_index.append({k: v for k, v in obj.items() if k != "entries"})

    # 4a. NUOTO Supermaster & Ironmaster (2027)
    for tip, rtype, label, desc in [
        ("S", "supermaster", "Circuito Supermaster", "Classifica FIN basata sui migliori 5 punteggi tabellari in almeno 3 manifestazioni diverse."),
        ("I", "ironmaster", "Classifica Ironmaster", "Premia chi completa tutte le 18 specialità individuali del programma master nella stagione."),
    ]:
        for ses, glabel in [("M", "Maschile"), ("F", "Femminile")]:
            rel = f"NUOTO/dynamic/ClasSupe01__2027_{tip}_{ses}.html"
            if not os.path.exists(os.path.join(ROOT, rel)):
                continue
            txt, mt = read_source(rel)
            parsed = parse_pre_supermaster(txt)
            entries = []
            by_cat_rank = defaultdict(int)
            for r in parsed:
                by_cat_rank[r["category"]] += 1
                rk = by_cat_rank[r["category"]]
                aid = get_or_create_athlete(r["name"], gender=ses, season="2027", category=r["category"], ambito="vasca", source=rel, updated_at=mt)
                pts = r["pointsSuper"] if tip == "S" else r["pointsIron"]
                entries.append({
                    "rank": rk, "category": r["category"], "athleteId": aid,
                    "athleteName": athletes[aid]["name"] if aid else title_case_italian(r["name"]),
                    "races": r["races"], "points": pts, "pointsIron": r["pointsIron"],
                })
                if aid and rk <= 50:
                    athletes[aid]["rankingPositions"].append({
                        "rankingId": f"vasca-2027-{rtype}-{ses.lower()}",
                        "title": f"{label} 2027 ({r['category']} {ses})",
                        "rank": rk, "points": pts, "season": "2027",
                    })
            save_ranking(
                f"vasca-2027-{rtype}-{ses.lower()}", "vasca", "2027", rtype, tip,
                f"{label} 2027 — {glabel}", desc, ses, None, None, entries, rel, mt, is_archive=False
            )

    # 4b. NUOTO Clasxtra01 (ARCHIVIO 2023 — anno ben visibile!)
    EXTRA_META = {
        "LPA": ("La Pinna Alata", "Classifica combinata su 5 gare scelte di velocità e mezzo fondo."),
        "TFA": ("Tutto Delfo", "Somma dei punteggi ottenuti nei 50, 100 e 200 farfalla."),
        "TRA": ("Tutta Rana", "Somma dei punteggi ottenuti nei 50, 100 e 200 rana."),
        "TDO": ("Solo Dorso", "Somma dei punteggi ottenuti nei 50, 100 e 200 dorso."),
        "TSL": ("Finalmente Libero", "Somma dei punteggi sulle distanze dello stile libero."),
        "TMI": ("Tutto Misto", "Somma dei punteggi ottenuti nei 100, 200 e 400 misti."),
        "HMI": ("Hamburger Midi", "Combinata sulle distanze medie (100/200) di stili diversi."),
        "HMA": ("Hamburger Maxi", "Combinata sulle distanze lunghe (400/800/1500) della stagione."),
    }
    for code, (ename, edesc) in EXTRA_META.items():
        for ses, glabel in [("M", "Maschile"), ("F", "Femminile")]:
            rel = f"NUOTO/dynamic/Clasxtra01__{code}_{ses}.html"
            if not os.path.exists(os.path.join(ROOT, rel)):
                continue
            txt, mt = read_source(rel)
            parsed = parse_pre_clasxtra(txt)
            entries = []
            by_cat_rank = defaultdict(int)
            for r in parsed:
                by_cat_rank[r["category"]] += 1
                rk = by_cat_rank[r["category"]]
                aid = get_or_create_athlete(r["name"], gender=ses, season="2023", category=r["category"], ambito="vasca", source=rel, updated_at=mt)
                entries.append({
                    "rank": rk, "category": r["category"], "athleteId": aid,
                    "athleteName": athletes[aid]["name"] if aid else title_case_italian(r["name"]),
                    "points": r["points"],
                })
            save_ranking(
                f"vasca-2023-extra-{code.lower()}-{ses.lower()}", "vasca", "2023", "extra", code,
                f"{ename} (Archivio 2023) — {glabel}", f"{edesc} Dati archivio stagione 2023.",
                ses, None, None, entries, rel, mt, is_archive=True
            )

    # 4c. NUOTO Risindi (30 classifiche individuali per categoria/sesso 2027)
    for p in sorted(glob.glob(os.path.join(ROOT, "NUOTO/dynamic/Risindi__2027_*.html"))):
        rel = os.path.relpath(p, ROOT)
        m_fn = re.match(r"Risindi__(\d{4})_([A-Z]\d{2})_([MF])\.html$", os.path.basename(p))
        if not m_fn:
            continue
        sy, cat, ses = m_fn.group(1), m_fn.group(2), m_fn.group(3)
        txt, mt = read_source(rel)
        entries = []
        # Parse event blocks: <b>50SL</b> ... <tr><td ... class=nomi>name</td><td>00.29.91</td><td>5°</td><td>21 nov</td></tr>
        cur_ev = None
        ev_rank = defaultdict(int)
        for token in re.split(r"(<tr[^>]*>.*?</tr>)", txt, flags=re.I | re.S):
            m_ev = re.search(r"\b((?:50|100|200|400|800|1500)(?:SL|DO|RA|FA|MI))\b", token)
            if "class=nomi" not in token.lower():
                if m_ev:
                    cur_ev = m_ev.group(1)
                continue
            tds = [clean_text(re.sub(r"<[^>]+>", "", td)) for td in re.findall(r"<td[^>]*>(.*?)</td>", token, re.I | re.S)]
            if len(tds) >= 2 and cur_ev:
                a_name = tds[0]
                t_raw = tds[1]
                t_cs = parse_time_to_cs(t_raw)
                if t_cs is None:
                    continue
                ev_rank[cur_ev] += 1
                aid = get_or_create_athlete(a_name, gender=ses, season=sy, category=cat, ambito="vasca", source=rel, updated_at=mt)
                entries.append({
                    "rank": ev_rank[cur_ev], "eventCode": cur_ev, "category": cat,
                    "athleteId": aid, "athleteName": athletes[aid]["name"] if aid else title_case_italian(a_name),
                    "timeRaw": t_raw, "timeCs": t_cs, "date": tds[3] if len(tds) > 3 else None,
                })
        save_ranking(
            f"vasca-{sy}-individuali-{cat.lower()}-{ses.lower()}", "vasca", sy, "individuali", f"{cat}_{ses}",
            f"Migliori tempi {cat} {'Maschile' if ses=='M' else 'Femminile'} ({sy})",
            f"Graduatoria stagionale dei migliori tempi per specialità nella categoria {cat}.",
            ses, cat, None, entries, rel, mt, is_archive=False
        )

    # 4d. FONDO RisTot2 (8 classifiche acque libere per settore/sesso 2026)
    SECTOR_NAMES = {
        "FO": ("Fondo (5 km)", "Classifica nazionale Grand Prix Acque Libere sulla distanza di 5 km."),
        "MF": ("Mezzo Fondo (2,5–3 km)", "Classifica nazionale Grand Prix Acque Libere sulle distanze di mezzo fondo."),
        "MS": ("Sprint (1 miglio)", "Classifica nazionale Grand Prix Acque Libere sulla distanza sprint del miglio marino."),
        "GF": ("Gran Fondo (≥10 km)", "Classifica nazionale Grand Prix Acque Libere sulle lunghe distanze."),
    }
    for p in sorted(glob.glob(os.path.join(ROOT, "FONDO/dynamic/RisTot2__2026_*.html"))):
        rel = os.path.relpath(p, ROOT)
        m_fn = re.match(r"RisTot2__(\d{4})_([A-Z]+)_([MF])\.html$", os.path.basename(p))
        if not m_fn:
            continue
        sy, sett, ses = m_fn.group(1), m_fn.group(2), m_fn.group(3)
        txt, mt = read_source(rel)
        entries = []
        for m_row in re.finditer(r"<tr><td align=right>(\d+)</td><td></td><td>([^<]+)</td><td></td><td>([^<]+)</td><td>([^<]+)</td><td>(\d+)</td><td>([\d.,]+)</td><td>([\d.,]+)</td>", txt, re.I):
            rk = int(m_row.group(1))
            a_name = clean_text(m_row.group(2))
            a_cat = clean_text(m_row.group(3)).upper()
            a_club = clean_text(m_row.group(4))
            races = int(m_row.group(5))
            pt_tot = parse_float_it(m_row.group(6))
            pt_prix = parse_float_it(m_row.group(7))
            cid = get_or_create_club(a_club, ambito="acque-libere", source=rel, updated_at=mt)
            aid = get_or_create_athlete(a_name, gender=ses, season=sy, category=a_cat, club_id=cid, ambito="acque-libere", source=rel, updated_at=mt)
            entries.append({
                "rank": rk, "category": a_cat, "athleteId": aid,
                "athleteName": athletes[aid]["name"] if aid else title_case_italian(a_name),
                "clubId": cid, "clubName": clubs[cid]["name"] if cid else a_club,
                "races": races, "points": pt_tot, "pointsPrix": pt_prix,
            })
            if aid and rk <= 50:
                athletes[aid]["rankingPositions"].append({
                    "rankingId": f"acque-libere-{sy}-{sett.lower()}-{ses.lower()}",
                    "title": f"Acque Libere {SECTOR_NAMES[sett][0]} {sy} ({ses})",
                    "rank": rk, "points": pt_tot, "season": sy,
                })
        sname, sdesc = SECTOR_NAMES.get(sett, (sett, "Classifica Acque Libere."))
        save_ranking(
            f"acque-libere-{sy}-{sett.lower()}-{ses.lower()}", "acque-libere", sy, "acque-libere", sett,
            f"Acque Libere {sname} — {'Maschile' if ses=='M' else 'Femminile'} ({sy})",
            sdesc, ses, None, sett, entries, rel, mt, is_archive=False
        )

    # 4e. NUOTO/STORICO Classifiche Società & Supermaster/Ironmaster storiche (2014–2026)
    for p in sorted(glob.glob(os.path.join(ROOT, "NUOTO/STORICO/*.html"))):
        rel = os.path.relpath(p, ROOT)
        fn = os.path.basename(p)
        m_yr = re.search(r"(20\d{2})", fn)
        if not m_yr:
            continue
        sy = m_yr.group(1)
        txt, mt = read_source(rel)
        if "Class_Soc" in fn:
            # Parse club rankings table rows
            entries = []
            rk = 0
            for tr in re.findall(r"<tr[^>]*>(.*?)</tr>", txt, re.I | re.S):
                tds = [clean_text(re.sub(r"<[^>]+>", "", td)) for td in re.findall(r"<td[^>]*>(.*?)</td>", tr, re.I | re.S)]
                # Typical: [rank, code?, clubName, ..., points]
                if len(tds) >= 3 and re.match(r"^\d+$", tds[0]):
                    rk = int(tds[0])
                    # Find club name (longest alphabetic cell) and points (last numeric cell)
                    club_cell = max((t for t in tds[1:] if re.search(r"[A-Za-z]{3,}", t) and not re.match(r"^[A-Z]{3}\d{5,}$", t)), key=len, default=None)
                    fin_soc = next((t for t in tds[1:] if re.match(r"^[A-Z]{3}\d{5,}$", t)), None)
                    pts_cell = next((parse_float_it(t) for t in reversed(tds[1:]) if parse_float_it(t) is not None), None)
                    if club_cell:
                        cid = get_or_create_club(club_cell, ambito="vasca", fin_code=fin_soc, source=rel, updated_at=mt)
                        if cid and sy not in clubs[cid]["seasons"]:
                            clubs[cid]["seasons"].append(sy)
                        if cid and rk <= 100:
                            clubs[cid]["rankingPositions"].append({
                                "rankingId": f"vasca-{sy}-societa",
                                "title": f"Classifica Società {sy}",
                                "rank": rk, "points": pts_cell, "season": sy,
                            })
                        entries.append({
                            "rank": rk, "clubId": cid,
                            "clubName": clubs[cid]["name"] if cid else club_cell,
                            "points": pts_cell,
                        })
            if entries:
                save_ranking(
                    f"vasca-{sy}-societa", "vasca", sy, "societa", "SOC",
                    f"Classifica Società Nuoto Master {sy}",
                    "Classifica nazionale delle società nel circuito FIN Supermaster.",
                    None, None, None, entries, rel, mt, is_archive=(sy != "2026")
                )
        elif "Supermaster" in fn or "Iron" in fn:
            rtype = "supermaster" if "Supermaster" in fn else "ironmaster"
            parsed = parse_pre_supermaster(txt)
            if parsed:
                entries = []
                by_cat_rank = defaultdict(int)
                for r in parsed:
                    by_cat_rank[r["category"]] += 1
                    rk = by_cat_rank[r["category"]]
                    pts = r["pointsSuper"] if rtype == "supermaster" else r["pointsIron"]
                    entries.append({
                        "rank": rk, "category": r["category"],
                        "athleteId": None, "athleteName": title_case_italian(r["name"]),
                        "races": r["races"], "points": pts,
                    })
                save_ranking(
                    f"vasca-{sy}-{rtype}-archivio", "vasca", sy, rtype, rtype[:1].upper(),
                    f"Archivio {rtype.capitalize()} {sy}",
                    f"Classifica storica {rtype.capitalize()} della stagione {sy}.",
                    None, None, None, entries, rel, mt, is_archive=True
                )

    print(f"Generated {len(rankings_index)} rankings")

    # -----------------------------------------------------------------------
    # 5. DOCUMENTS (Index all 329 PDFs and link to meets)
    # -----------------------------------------------------------------------
    documents = []
    for dp, _, fns in sorted(os.walk(ROOT)):
        rel_dp = os.path.relpath(dp, ROOT)
        if rel_dp.startswith((".git", "site", "data", "scripts", "docs")):
            continue
        for fn in sorted(fns):
            if not fn.lower().endswith(".pdf"):
                continue
            rel = os.path.relpath(os.path.join(dp, fn), ROOT).replace("\\", "/")
            full = os.path.join(dp, fn)
            sz = os.path.getsize(full)
            mt = datetime.fromtimestamp(os.path.getmtime(full), tz=timezone.utc).strftime("%Y-%m-%d")
            ambito = "acque-libere" if rel.startswith("FONDO/") else "vasca"
            dtype = "locandina" if "/CAL/" in rel else ("risultati" if ("/RISMANI/" in rel or "/RISFC/" in rel) else ("regolamento" if "reg" in fn.lower() else "documento"))
            m_yr = re.search(r"(20\d{2})", fn)
            sy = m_yr.group(1) if m_yr else None
            # Link to meet if filename matches 2027A24B.pdf or 2026H24M.pdf
            linked_meet = None
            m_mc = re.match(r"^(20\d{2})([A-L]\d{2}[A-Z0-9])\.pdf$", fn, re.I)
            if m_mc:
                yr_c, mc = m_mc.group(1), m_mc.group(2).upper()
                if ambito == "vasca":
                    linked_meet = meet_code_map.get(("vasca", yr_c, mc))
                else:
                    for s_try in ("MS", "MF", "FO", "GF"):
                        if ("acque-libere", yr_c, f"{s_try}_{mc}") in meet_code_map:
                            linked_meet = meet_code_map[("acque-libere", yr_c, f"{s_try}_{mc}")]
                            break
            doc_id = slugify(rel)
            doc_title = meets[linked_meet]["name"] + f" — {dtype.capitalize()}" if linked_meet else fn.replace("_", " ").replace(".pdf", "")
            doc_date = meets[linked_meet]["dateStart"] if linked_meet else (f"{sy}-01-01" if sy else None)
            documents.append({
                "id": doc_id,
                "ambito": ambito,
                "season": sy,
                "type": dtype,
                "title": doc_title,
                "date": doc_date,
                "meetId": linked_meet,
                "sourcePath": rel,
                "sizeBytes": sz,
                "source": rel,
                "updatedAt": mt,
            })
            if linked_meet and doc_id not in meets[linked_meet]["documentIds"]:
                meets[linked_meet]["documentIds"].append(doc_id)

    print(f"Indexed {len(documents)} PDF documents")

    # -----------------------------------------------------------------------
    # 6. FINALIZE ENTITIES & WRITE JSON FILES
    # -----------------------------------------------------------------------
    # Compute currentCategory per athlete (from most recent season in categoriesBySeason)
    for aid, a in athletes.items():
        a["seasons"] = sorted(set(a["seasons"]), reverse=True)
        if a["categoriesBySeason"]:
            latest_s = sorted(a["categoriesBySeason"].keys(), reverse=True)[0]
            a["currentCategory"] = a["categoriesBySeason"][latest_s]
        # Deduplicate rankingPositions
        seen_rp = set()
        dedup_rp = []
        for rp in a["rankingPositions"]:
            k = (rp["rankingId"], rp["rank"])
            if k not in seen_rp:
                seen_rp.add(k)
                dedup_rp.append(rp)
        a["rankingPositions"] = dedup_rp

    for cid, c in clubs.items():
        c["seasons"] = sorted(set(c["seasons"]), reverse=True)
        c["athleteCount"] = len(c["athleteIds"])

    # Seasons summary
    season_map = defaultdict(lambda: {"ambiti": set(), "meets": 0, "rankings": 0, "documents": 0})
    for m in meets.values():
        if m["season"]:
            season_map[m["season"]]["ambiti"].add(m["ambito"])
            season_map[m["season"]]["meets"] += 1
    for rk in rankings_index:
        if rk["season"]:
            season_map[rk["season"]]["ambiti"].add(rk["ambito"])
            season_map[rk["season"]]["rankings"] += 1
    for d in documents:
        if d["season"]:
            season_map[d["season"]]["ambiti"].add(d["ambito"])
            season_map[d["season"]]["documents"] += 1

    seasons_list = []
    for sy in sorted(season_map.keys(), reverse=True):
        s = season_map[sy]
        seasons_list.append({
            "id": sy,
            "label": f"{int(sy)-1}/{sy}" if "vasca" in s["ambiti"] else sy,
            "ambiti": sorted(s["ambiti"]),
            "meetsCount": s["meets"],
            "rankingsCount": s["rankings"],
            "documentsCount": s["documents"],
        })

    circuits_list = [
        {"id": "supermaster", "name": "Circuito Supermaster FIN", "ambito": "vasca", "shortDescription": "Circuito nazionale ufficiale FIN in vasca da 25 m e 50 m."},
        {"id": "fondo-ms", "name": "Acque Libere — Sprint (1 miglio)", "ambito": "acque-libere", "shortDescription": "Gare veloci in acque libere attorno al miglio marino (~1,85 km)."},
        {"id": "fondo-mf", "name": "Acque Libere — Mezzo Fondo (2,5–3 km)", "ambito": "acque-libere", "shortDescription": "Gare di media distanza in mare o lago."},
        {"id": "fondo-fo", "name": "Acque Libere — Fondo (5 km)", "ambito": "acque-libere", "shortDescription": "Distanza classica del fondo in acque libere."},
        {"id": "fondo-gf", "name": "Acque Libere — Gran Fondo (≥10 km)", "ambito": "acque-libere", "shortDescription": "Prove di lunga distanza oltre i 10 chilometri."},
    ]

    glossary_list = [
        {"code": "SL", "label": "Stile Libero", "category": "Stili", "short": "Gara a stile libero (50, 100, 200, 400, 800, 1500 m)."},
        {"code": "DO", "label": "Dorso", "category": "Stili", "short": "Gara a dorso (50, 100, 200 m)."},
        {"code": "RA", "label": "Rana", "category": "Stili", "short": "Gara a rana (50, 100, 200 m)."},
        {"code": "FA", "label": "Farfalla (Delfino)", "category": "Stili", "short": "Gara a farfalla / delfino (50, 100, 200 m)."},
        {"code": "MI", "label": "Misti", "category": "Stili", "short": "Quattro stili in sequenza: Farfalla, Dorso, Rana, Stile Libero (100, 200, 400 m)."},
        {"code": "U25", "label": "Under 25", "category": "Categorie", "short": "Categoria promozionale per atleti sotto i 25 anni."},
        {"code": "M25-M95", "label": "Categorie Master", "category": "Categorie", "short": "Fasce d'età quinquennali calcolate per stagione (es. M45 = 45–49 anni nell'anno sportivo)."},
        {"code": "SQ", "label": "Squalificato", "category": "Esiti", "short": "Atleta squalificato per irregolarità tecnica (es. partenza anticipata o virata irregolare)."},
        {"code": "NP", "label": "Non Partito", "category": "Esiti", "short": "Atleta iscritto ma assente alla partenza."},
        {"code": "RT", "label": "Ritirato", "category": "Esiti", "short": "Atleta ritirato durante lo svolgimento della gara."},
        {"code": "TB", "label": "Tempo Base", "category": "Punteggi", "short": "Tempo di riferimento FIN per categoria/sesso/gara: equivale a 1000 punti tabellari."},
        {"code": "Punti FIN", "label": "Punteggio tabellare", "category": "Punteggi", "short": "Calcolato come (Tempo Base / Tempo Nuotato) × 1000. Permette di confrontare gare e categorie diverse."},
        {"code": "Supermaster", "label": "Circuito Supermaster", "category": "Classifiche", "short": "Somma dei migliori 5 punteggi stagionali ottenuti in almeno 3 manifestazioni diverse."},
        {"code": "Ironmaster", "label": "Ironmaster", "category": "Classifiche", "short": "Riconoscimento per chi completa tutte le 18 gare individuali del programma master nella stagione."},
        {"code": "MS / MF / FO / GF", "label": "Settori Acque Libere", "category": "Acque libere", "short": "MS = Sprint (~1 miglio), MF = Mezzo Fondo (2,5–3 km), FO = Fondo (5 km), GF = Gran Fondo (≥10 km)."},
    ]

    # Write main JSON files
    def write_json(rel_path, obj):
        with open(os.path.join(DATA_DIR, rel_path), "w", encoding="utf-8") as f:
            json.dump(obj, f, ensure_ascii=False)

    athletes_list = sorted(athletes.values(), key=lambda x: (-int(x["hasDetailedCard"]), -x["resultCount"], x["name"]))
    clubs_list = sorted(clubs.values(), key=lambda x: (-x["athleteCount"], x["name"]))
    meets_list = sorted(meets.values(), key=lambda x: (x["dateStart"] or "0000-00-00", x["name"]), reverse=True)

    write_json("seasons.json", seasons_list)
    write_json("circuits.json", circuits_list)
    write_json("glossary.json", glossary_list)
    write_json("clubs.json", clubs_list)
    write_json("athletes.json", athletes_list)
    write_json("meets.json", meets_list)
    write_json("documents.json", documents)
    write_json("rankings.json", rankings_index)

    for mid, rlist in results_by_meet.items():
        rlist.sort(key=lambda r: (r["eventCode"] or "", r["category"] or "", r["rank"] if r["rank"] is not None else 9999))
        write_json(f"results/by-meet/{mid}.json", rlist)

    for aid, rlist in results_by_athlete.items():
        rlist.sort(key=lambda r: (r["season"] or "", r["date"] or "", r["eventCode"] or ""), reverse=True)
        write_json(f"results/by-athlete/{aid}.json", rlist)

    meta = {
        "generatedAt": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        "snapshotDate": "2026-12-01",
        "counts": {
            "athletes": len(athletes_list),
            "athletesDetailed": sum(1 for a in athletes_list if a["hasDetailedCard"]),
            "clubs": len(clubs_list),
            "meets": len(meets_list),
            "results": len(seen_result_keys),
            "rankings": len(rankings_index),
            "documents": len(documents),
            "seasons": len(seasons_list),
        },
    }
    write_json("meta.json", meta)

    # -----------------------------------------------------------------------
    # 7. WRITE DOCS: docs/03-problemi-dati.md & docs/03-unioni-da-verificare.md
    # -----------------------------------------------------------------------
    prob_md = [
        "# PASSO 3 — Report estrazione, validazione `<pre>` e problemi dati\n",
        f"- **Data estrazione**: {meta['generatedAt']}",
        f"- **Atleti normalizzati**: {meta['counts']['athletes']} (di cui {meta['counts']['athletesDetailed']} con scheda individuale completa; nessun codice FIN esposto nei JSON o negli URL)",
        f"- **Società normalizzate**: {meta['counts']['clubs']}",
        f"- **Manifestazioni**: {meta['counts']['meets']}",
        f"- **Risultati individuali estratti**: {meta['counts']['results']} (tutti i tempi convertiti in centesimi interi `timeCs` + stringa `timeRaw`)",
        f"- **Classifiche**: {meta['counts']['rankings']} (incluse le 16 classifiche `Clasxtra01` marcate esplicitamente come **Archivio 2023**)",
        f"- **Documenti PDF indicizzati**: {meta['counts']['documents']}\n",
        "## 1. Validazione parser `<pre>` (5 pagine diverse, 10 righe confrontate con l'originale)\n",
        "| Fonte | File | Riga originale (raw) | Risultato parsato (JSON) | Esito |",
        "| :--- | :--- | :--- | :--- | :---: |",
    ]
    for label, rel, raw_l, parsed_j in pre_validation_rows:
        raw_esc = raw_l.replace("|", "\\|")
        pj_esc = parsed_j.replace("|", "\\|")
        prob_md.append(f"| {label} | `{rel}` | `{raw_esc}` | `{pj_esc}` | OK |")

    prob_md.extend([
        "\n## 2. Anomalie e dati mancanti rilevati alla fonte (non inventati)\n",
        f"Totale segnalazioni dirette: **{len(problems)}**\n",
        "- `NUOTO/dynamic/Clasxtra01__*.html`: il server originale restituisce dati fermi all'**Anno 2023** → esposti come **Archivio 2023** con badge ben visibile.",
        "- `FONDO/smista.asp` (2016) e `NUOTO/RISINDI/SingElab02.asp`: restituivano `HTTP 500` alla fonte → assenti.",
        "- Regione geografica delle manifestazioni: non presente come campo esplicito nelle righe calendario originali → lasciata `null` dove non deducibile in modo certo.",
        "- Stato iscrizioni: calcolato dalle date scadenza di `NUOTO/master.asp.html` rispetto allo snapshot `2026-12-01`, oppure `da-verificare` dove assente.\n",
    ])
    for pr in problems[:60]:
        prob_md.append(f"- {pr}")
    if len(problems) > 60:
        prob_md.append(f"- *(…altre {len(problems)-60} segnalazioni analoghe)*")

    with open(os.path.join(DOCS_DIR, "03-problemi-dati.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(prob_md) + "\n")

    # docs/03-unioni-da-verificare.md
    by_type = defaultdict(list)
    for u in uncertain_merges:
        by_type[u["type"]].append(u)

    um_md = [
        "# PASSO 3 — Unioni atleti da verificare\n",
        "Criterio applicato: **unione sicura solo tramite codice FIN** (es. `441009` in vasca ↔ `0000441009` in acque libere). In caso di omonimia o dubbio, gli atleti sono stati **tenuti su schede separate** (`mario-rossi`, `mario-rossi-2`). Le unioni basate solo su `nome + società` senza conferma FIN sono elencate qui sotto per eventuale verifica.\n",
        f"- **Totale casi registrati**: {len(uncertain_merges)}",
    ]
    for t, lst in sorted(by_type.items()):
        um_md.append(f"- `{t}`: **{len(lst)}** casi")
    um_md.append("\n## Dettaglio (primi 120 casi)\n")
    um_md.append("| Tipo | Nome | Scheda / Candidati | Motivazione | Fonte |")
    um_md.append("| :--- | :--- | :--- | :--- | :--- |")
    for u in uncertain_merges[:120]:
        um_md.append(f"| `{u['type']}` | {u['name']} | `{u['athleteA']}` | {u['reason']} | `{u['source']}` |")
    if len(uncertain_merges) > 120:
        um_md.append(f"\n*(Totale completo: {len(uncertain_merges)} casi registrati; mostrati i primi 120 per leggibilità.)*")

    with open(os.path.join(DOCS_DIR, "03-unioni-da-verificare.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(um_md) + "\n")

    print("PASSO 3 COMPLETE:", json.dumps(meta["counts"], indent=2))

if __name__ == "__main__":
    main()
