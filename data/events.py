"""Builds the event register: one row per flood event, linked to BNPB desa IDs (Kemendagri codes)."""

import csv
import datetime as dt
import difflib
import html
import re
from pathlib import Path

import openpyxl

CURATED = Path(__file__).parent / "curated"

KAB_CODE = {
    "BANGKA": "19.01",
    "BELITUNG": "19.02",
    "BANGKASELATAN": "19.03",
    "BANGKATENGAH": "19.04",
    "BANGKABARAT": "19.05",
    "BELITUNGTIMUR": "19.06",
    "KOTAPANGKALPINANG": "19.71",
    "PANGKALPINANG": "19.71",
}
# Spellings that differ between sources and BNPB boundaries.
ALIASES = {
    "MENTOK": "MUNTOK",
    "GENAS": "GEDUNGNASIONAL",
    "REJASARI": "REJOSARI",
    "TUATUNUINDAH": "TUATUNU",
    "AIRKELAPATUJUH": "AIRKEPALATUJUH",
    "JABUS": "JEBUS",
    "PANGKANIUR": "PANGKALNIUR",
    "KECE": "KACE",
    "AIRMADU": "AIKMADU",
    "DAMAI": "KAMPONGDAMAI",
    "KPDAMAI": "KAMPONGDAMAI",
}
MONTHS = {m: i + 1 for i, m in enumerate(["JANUARI", "FEBRUARI", "MARET", "APRIL", "MEI", "JUNI", "JULI", "AGUSTUS", "SEPTEMBER", "OKTOBER", "NOVEMBER", "DESEMBER"])}
PREFIX = re.compile(r"^(DESA|DS|KELURAHAN|KEL|KEC|KECAMATAN|DUSUN|DSN|KAMPUNG)\b\.?\s*", re.I)


def norm(name: str) -> str:
    key = re.sub(r"[^A-Z0-9]", "", PREFIX.sub("", name.strip().upper()))
    return ALIASES.get(key, key)


def flood_type(text: str) -> str:
    t = text.upper()
    if "ROB" in t or "PASANG" in t:
        return "rob"
    if "BANDANG" in t:
        return "bandang"
    return "banjir"


def parse_date(text: str) -> str | None:
    """Indonesian dates such as 'Senin, 10 Oktober 2022' or '17 Desember 2024, 08:40 WIB'."""
    m = re.search(r"(\d{1,2})\s+([A-Za-z]+)\s+(\d{4})", text)
    if not m or m.group(2).upper() not in MONTHS:
        return None
    return dt.date(int(m.group(3)), MONTHS[m.group(2).upper()], int(m.group(1))).isoformat()


class Gazetteer:
    """Looks up BNPB desa by name within a kabupaten, and optionally a kecamatan."""

    def __init__(self, desa_features, kec_features):
        self.desa = []
        for f in desa_features:
            a = f["attributes"]
            self.desa.append({"id": a["KDEPUM"], "kab": a["KDPKAB"], "kec": norm(a["WADMKC"]), "key": norm(a["NAMOBJ"]), "name": a["NAMOBJ"]})
        self.kec = {}
        for f in kec_features:
            a = f["attributes"]
            if a["KDCPUM"].strip():
                self.kec[(a["KDPKAB"], norm(a["WADMKC"]))] = a["KDCPUM"]
        self.misses: list[tuple[str, str, str, str]] = []

    def kec_code(self, kab: str, kec: str) -> str | None:
        return self.kec.get((kab, norm(kec))) if kec else None

    def _match(self, pool: list[dict], key: str) -> str | None:
        exact = [d for d in pool if d["key"] == key]
        if len(exact) == 1:
            return exact[0]["id"]
        close = difflib.get_close_matches(key, [d["key"] for d in pool], n=2, cutoff=0.88)
        if len(close) == 1 or (close and difflib.SequenceMatcher(None, key, close[0]).ratio() > 0.95):
            return next(d["id"] for d in pool if d["key"] == close[0])
        return None

    def find(self, kab: str, name: str, kec: str | None = None, source: str = "", record_miss: bool = True) -> str | None:
        """Sources sometimes put a desa under the wrong kecamatan, so a miss in the kecamatan retries the kabupaten."""
        key = norm(name)
        if not key:
            return None
        pool = [d for d in self.desa if d["kab"] == kab]
        in_kec = [d for d in pool if kec and d["kec"] == norm(kec)]
        found = (in_kec and self._match(in_kec, key)) or self._match(pool, key)
        if not found and record_miss:
            self.misses.append((source, kab, kec or "", name))
        return found or None

    def find_in_text(self, kab: str, text: str, kec: str | None = None) -> list[str]:
        """Desa of the kabupaten (or kecamatan) whose full name appears in free text."""
        t = " " + re.sub(r"[^A-Z0-9]+", " ", text.upper()) + " "
        # "Kec. Bukit Intan" names a kecamatan; remove it so Kelurahan Bukitintan does not match.
        for kb, k in self.kec:
            if kb == kab:
                t = re.sub(r"\bKEC(AMATAN)?\s*" + r"\s*".join(k), " ", t)
        squeezed = t.replace(" ", "")
        for alias, target in ALIASES.items():
            if len(alias) >= 5:
                squeezed = squeezed.replace(alias, target)
        hits = []
        for d in self.desa:
            if d["kab"] != kab or (kec and d["kec"] != norm(kec)):
                continue
            spaced = " " + re.sub(r"[^A-Z0-9]+", " ", d["name"].upper()).strip() + " "
            if spaced in t or (len(d["key"]) >= 8 and d["key"] in squeezed):
                hits.append(d)
        kec_names = {k for (kb, k) in self.kec if kb == kab}
        named_kec = {k for k in kec_names if k in squeezed}
        keep = []
        for d in hits:
            # "Kec. Koba" names the kecamatan, not Kelurahan Koba, when another hit lies in Koba.
            if d["key"] in kec_names and d["key"] == d["kec"] and any(o is not d and o["kec"] == d["kec"] for o in hits):
                continue
            # Two desa share a name (Air Duren): keep the one whose kecamatan the text names.
            twins = [o for o in hits if o["key"] == d["key"]]
            if len(twins) > 1 and d["kec"] not in named_kec:
                continue
            keep.append(d["id"])
        return keep


def event(**kw) -> dict:
    base = {"date": None, "type": "banjir", "kab": None, "kec": None, "desa": [], "place": "", "houses": None, "people": None, "depth_cm": None, "note": "", "sources": [], "lat": None, "lon": None}
    base.update(kw)
    return base


def from_dibi(rows: list[dict], gaz: Gazetteer) -> list[dict]:
    out = []
    for r in rows:
        if "banjir" not in r["hazard_name"].lower():
            continue
        kab = r["regency_code"]
        desa, kec = [], None
        for line in (r.get("location") or "").splitlines():
            line = line.strip()
            if re.match(r"(?i)kec(amatan)?\b", line):
                kec = PREFIX.sub("", line).strip()
            elif re.match(r"(?i)(ds|desa|kel|kelurahan)\b", line):
                # Lines are usually one name ("Ds. Puput") but some pack several places with kecamatan.
                found = [gaz.find(kab, line, kec, record_miss=False)] if len(line) < 40 else []
                found = [f for f in found if f] or gaz.find_in_text(kab, line)
                if not found:
                    gaz.misses.append(("DIBI", kab, kec or "", line))
                desa += found
        out.append(
            event(
                date=r["occurred_on"],
                type=flood_type(r["event_name"] + " " + r["hazard_name"]),
                kab=kab,
                kec=gaz.kec_code(kab, kec) if kec else None,
                desa=desa,
                place=(r.get("location") or "").replace("\n", ", "),
                houses=r["houses_damaged"] or None,
                people=r["affected_displaced"] or None,
                sources=[{"id": "dibi", "url": f"https://gis.bnpb.go.id/api/v1/disasters?province=19&from={r['occurred_on']}&to={r['occurred_on']}"}],
            )
        )
    return out


def from_pangkalpinang(rows: list[dict], gaz: Gazetteer) -> list[dict]:
    out = []
    for r in rows:
        desa = gaz.find("19.71", r["kelurahan"], r["kecamatan"], "BPBD Pangkalpinang")
        depth = re.findall(r"(\d+)\s*(?:s\.?d\.?|-|–|sampai)?\s*(\d+)?\s*cm", r.get("chronology", ""), re.I)
        out.append(
            event(
                date=parse_date(r["when"]),
                type=flood_type(r["name"] + " " + r["chronology"]),
                kab="19.71",
                kec=gaz.kec_code("19.71", r["kecamatan"]),
                desa=[desa] if desa else [],
                place=f"{r['kelurahan']}, {r['kecamatan']}",
                depth_cm=max(int(x) for pair in depth for x in pair if x) if depth else None,
                note=html.unescape(r.get("chronology", ""))[:240],
                sources=[{"id": "bpbd-pangkalpinang", "url": r["url"]}],
                lat=r["lat"],
                lon=r["lon"],
            )
        )
    return out


def _rows(path: Path):
    ws = openpyxl.load_workbook(path, data_only=True).worksheets[0]
    return [[("" if c is None else str(c)).strip() for c in row] for row in ws.iter_rows(values_only=True)]


def from_belitung(paths: dict[int, Path], gaz: Gazetteer) -> list[dict]:
    from fetch import BELITUNG_XLSX

    out = []
    # 2020: one row per event; flood rows name the place in LOKASI.
    for row in _rows(paths[2020])[1:]:
        if len(row) > 3 and "BANJIR" in row[2].upper():
            out.append(event(date=parse_date(row[0]), type=flood_type(row[2]), kab="19.02", desa=gaz.find_in_text("19.02", row[3]), place=row[3].title(), sources=[{"id": "belitung-opendata", "url": BELITUNG_XLSX[2020]}]))
    # 2021: one row per RT; group rows of the same date, type and desa.
    groups: dict[tuple, dict] = {}
    for row in _rows(paths[2021])[1:]:
        if len(row) < 9 or "BANJIR" not in row[0].upper():
            continue
        date, kind = parse_date(row[1]), flood_type(row[0])
        desa = gaz.find("19.02", row[3], None, "Belitung 2021")
        g = groups.setdefault((date, kind, desa or row[3]), event(date=date, type=kind, kab="19.02", desa=[desa] if desa else [], place=row[3].title(), people=0, sources=[{"id": "belitung-opendata", "url": BELITUNG_XLSX[2021]}]))
        g["people"] += int(row[7]) if row[7].isdigit() else 0
    out += groups.values()
    # 2022: Kecamatan column, then a free-text location.
    for row in _rows(paths[2022]):
        if len(row) > 6 and "BANJIR" in row[3].upper():
            houses = row[7] if len(row) > 7 and row[7].isdigit() else None
            depth = re.findall(r"(\d+)\s*cm", " ".join(row[8:]))
            out.append(
                event(
                    date=parse_date(row[1]),
                    type=flood_type(row[3]),
                    kab="19.02",
                    kec=gaz.kec_code("19.02", row[4]),
                    desa=gaz.find_in_text("19.02", row[5], row[4]),
                    place=f"{row[5]}, {row[4]}",
                    houses=int(houses) if houses else None,
                    depth_cm=max(int(d) for d in depth) if depth else None,
                    note=" ".join(c for c in row[8:] if c and c != "-")[:240],
                    sources=[{"id": "belitung-opendata", "url": BELITUNG_XLSX[2022]}],
                )
            )
    return out


def from_sikok(pages: list[tuple[str, Path]], gaz: Gazetteer) -> list[dict]:
    """Bangka Tengah yearly flood-prone areas per kecamatan; the notes column names the desa that flooded."""
    out = []
    for url, path in pages:
        text = html.unescape(re.sub(r"<[^>]+>", " | ", path.read_text(errors="ignore")))
        start = text.find("Jumlah Kawasan Rawan Bencana Banjir")
        if start < 0:
            continue
        end = text.find("- Jumlah", start + 40)
        tokens = [t.strip() for t in text[start:end].split("|") if t.strip()]
        kec = None
        i = 0
        while i < len(tokens):
            t = tokens[i]
            if t.startswith("- ") and not t.startswith("- Jumlah"):
                kec = t[2:].strip()
            elif re.fullmatch(r"20\d\d", t) and kec and i + 3 < len(tokens):
                # Row: year | count | unit | source | notes, where notes may be missing.
                year, count = t, tokens[i + 1]
                nxt = tokens[i + 4] if i + 4 < len(tokens) else ""
                has_notes = nxt and not re.fullmatch(r"20\d\d", nxt) and not nxt.startswith("- ")
                notes = nxt if has_notes else ""
                if count.isdigit() and int(count) > 0:
                    desa = gaz.find_in_text("19.04", notes, kec)
                    out.append(event(date=year, kab="19.04", kec=gaz.kec_code("19.04", kec), desa=desa, place=notes[:200] or f"Kecamatan {kec}", note=f"{count} kawasan rawan banjir tercatat di Kecamatan {kec}.", sources=[{"id": "bateng-sikok", "url": url}]))
                i += 4 if has_notes else 3
            i += 1
    return out


def from_curated(gaz: Gazetteer) -> list[dict]:
    out = []
    with open(CURATED / "events.csv", newline="") as f:
        for r in csv.DictReader(f):
            kab = KAB_CODE[norm(r["kabupaten"])]
            names = [n for n in r["desa"].split(";") if n.strip()]
            desa = [d for d in (gaz.find(kab, n, r["kecamatan"] or None, "curated") for n in names) if d]
            num = lambda k: int(r[k]) if r[k].strip() else None
            out.append(
                event(
                    date=r["date"],
                    type=r["type"],
                    kab=kab,
                    kec=gaz.kec_code(kab, r["kecamatan"]),
                    desa=desa,
                    place=", ".join(names + ([r["kecamatan"]] if r["kecamatan"] else [])),
                    houses=num("houses"),
                    people=num("people"),
                    depth_cm=num("depth_cm"),
                    note=r["note"],
                    sources=[{"id": "curated", "title": r["source_title"], "url": r["source_url"]}],
                )
            )
    return out


def merge(events: list[dict]) -> list[dict]:
    """Joins reports of the same flood: same date and kabupaten, and overlapping desa (or none named)."""
    merged: list[dict] = []
    for e in sorted(events, key=lambda e: (e["date"] or "", e["kab"] or "")):
        if not e["date"]:
            continue
        twin = next(
            (m for m in merged if m["date"] == e["date"] and m["kab"] == e["kab"] and (set(m["desa"]) & set(e["desa"]) or (not m["desa"] and not e["desa"] and m["kec"] == e["kec"]))),
            None,
        )
        if not twin:
            merged.append(e)
            continue
        twin["desa"] = sorted(set(twin["desa"]) | set(e["desa"]))
        twin["sources"] += e["sources"]
        if e["type"] != "banjir":
            twin["type"] = e["type"]
        for k in ("houses", "people", "depth_cm"):
            if e[k] and (not twin[k] or e[k] > twin[k]):
                twin[k] = e[k]
        for k in ("lat", "lon", "kec"):
            twin[k] = twin[k] or e[k]
        if len(e["note"]) > len(twin["note"]):
            twin["note"] = e["note"]
    for i, e in enumerate(merged):
        e["id"] = f"e{i + 1:04d}"
    return merged


def rawan(gaz: Gazetteer) -> dict[str, list[dict]]:
    """Desa ID -> flood-prone listings from BPBD and kabupaten governments."""
    out: dict[str, list[dict]] = {}
    with open(CURATED / "rawan.csv", newline="") as f:
        for r in csv.DictReader(f):
            kab = KAB_CODE[norm(r["kabupaten"])]
            for name in r["desa"].split(";"):
                d = gaz.find(kab, name, r["kecamatan"] or None, "rawan")
                if d:
                    out.setdefault(d, []).append({"type": r["type"], "year": r["year"], "title": r["source_title"], "url": r["source_url"]})
    return out


def bmkg_history(gaz: Gazetteer) -> dict[str, list[dict]]:
    """Kecamatan code -> BMKG rob warnings on record."""
    out: dict[str, list[dict]] = {}
    with open(CURATED / "bmkg_rob_history.csv", newline="") as f:
        for r in csv.DictReader(f):
            code = gaz.kec_code(KAB_CODE[norm(r["kabupaten"])], r["kecamatan"])
            if code:
                out.setdefault(code, []).append({"start": r["start"], "end": r["end"], "url": r["source_url"]})
            else:
                gaz.misses.append(("bmkg", r["kabupaten"], r["kecamatan"], ""))
    return out
