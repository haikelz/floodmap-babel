"""Rebuilds every map layer in static/data/ from the raw sources.

    python data/build.py

Prints the validation checks from the PRD and writes data/report.md with the experiment results.
"""

import json
import random
from collections import defaultdict
from datetime import date
from pathlib import Path

import numpy as np
from scipy import ndimage

import events as ev
import fetch
import geo

OUT = Path(__file__).parent.parent / "static" / "data"
REPORT = Path(__file__).parent / "report.md"
KRB_HA = {"19.01": 101_643, "19.05": 96_755, "19.03": 146_620, "19.04": 79_850, "19.02": 72_878, "19.06": 99_687, "19.71": 4_501}
ROB_THRESHOLDS_M = [1, 1.5, 2, 2.5, 3, 4]
ROB_MAX_HA = 50_000  # about 3% of the province; a zone larger than this tells residents nothing
KOLONG_MIN_OCCURRENCE = 50  # % of observations with water, 1984-2021

SOURCES = [
    {"id": "inarisk-hazard", "title": "Indeks Bahaya Banjir InaRISK", "publisher": "BNPB", "url": "https://gis.bnpb.go.id/server/rest/services/inarisk/INDEKS_BAHAYA_BANJIR/ImageServer", "detail": "Raster indeks 0–1, piksel 100 m. Kelas: rendah < 0,33, sedang 0,33–0,66, tinggi > 0,66. Hanya banjir dari hujan dan sungai; banjir rob tidak termasuk."},
    {"id": "bnpb-boundaries", "title": "Batas administrasi desa, kecamatan, kabupaten", "publisher": "BNPB (InaRISK)", "url": "https://gis.bnpb.go.id/server/rest/services/inarisk/batas_administrasi/MapServer", "detail": "393 desa/kelurahan dengan kode Kemendagri dan BPS, disederhanakan sekitar 20 m."},
    {"id": "dibi", "title": "Data Informasi Bencana Indonesia (DIBI)", "publisher": "BNPB", "url": "https://gis.bnpb.go.id/api/v1/disasters?province=19", "detail": "Kejadian yang tercatat sebagai bencana. Banyak banjir kecil tidak masuk. Lokasi desa berupa teks bebas."},
    {"id": "bpbd-pangkalpinang", "title": "Info Bencana BPBD Kota Pangkalpinang", "publisher": "BPBD Kota Pangkalpinang", "url": "https://bpbd.pangkalpinangkota.go.id/index.php/info-bencana", "detail": "Satu halaman per kejadian dengan kelurahan, kronologi, dan titik lokasi. Data terakhir Desember 2024."},
    {"id": "belitung-opendata", "title": "Satu Data Kabupaten Belitung", "publisher": "BPBD Kabupaten Belitung", "url": "https://data.belitung.go.id/organization/badan-penanggulangan-bencana-daerah-kabupaten-belitung", "detail": "Daftar kejadian 2020, 2021 (banjir saja), dan 2022 per desa dan RT. Lisensi CC-BY."},
    {"id": "bateng-sikok", "title": "Sikok Data Kabupaten Bangka Tengah", "publisher": "BPBD Kabupaten Bangka Tengah", "url": "https://sikokdata.bangkatengahkab.go.id", "detail": "Jumlah kawasan rawan banjir per kecamatan per tahun, 2016–2024. Nama desa diambil dari kolom keterangan."},
    {"id": "curated", "title": "Berita dan laporan resmi yang dibaca satu per satu", "publisher": "BNPB, BPBD, Bangka Pos, ANTARA, dan lainnya", "url": "", "detail": "Setiap kejadian mencantumkan tautan sumbernya sendiri."},
    {"id": "rawan", "title": "Daftar desa rawan banjir", "publisher": "BPBD kabupaten, Perda, pemerintah kabupaten", "url": "", "detail": "Daftar yang disebut BPBD atau pemerintah daerah. Setiap baris mencantumkan sumbernya."},
    {"id": "bmkg-rob", "title": "Peringatan Dini Banjir Pesisir (Rob)", "publisher": "BMKG", "url": "https://maritim.bmkg.go.id/cuaca/peringatan/banjir", "detail": "Kecamatan yang diperingatkan BMKG berpotensi rob, per tanggal."},
    {"id": "copernicus-dem", "title": "Copernicus DEM GLO-90", "publisher": "European Space Agency", "url": "https://registry.opendata.aws/copernicus-dem/", "detail": "Model ketinggian permukaan 90 m. Mengukur puncak pohon dan atap, jadi daerah bangunan dan hutan tampak lebih tinggi dari tanahnya."},
    {"id": "jrc-gsw", "title": "JRC Global Surface Water", "publisher": "European Commission JRC", "url": "https://global-surface-water.appspot.com/", "detail": "Seberapa sering setiap piksel 30 m tergenang air, 1984–2021, dari citra Landsat."},
    {"id": "krb-prov", "title": "Dokumen Kajian Risiko Bencana Provinsi Kep. Bangka Belitung 2022–2026", "publisher": "BNPB", "url": "https://inarisk.bnpb.go.id/pdf/Kepulauan%20Bangka%20Belitung/Dokumen%20KRB%20Prov.%20Kepulauan%20Bangka%20Belitung_final%20draft.pdf", "detail": "Dipakai untuk memeriksa luas bahaya banjir per kabupaten."},
]

KAB_RECORDS = {
    "19.71": "Catatan paling lengkap: BPBD Kota mencatat setiap kejadian dengan kelurahan dan titik lokasi sampai Desember 2024.",
    "19.01": "Catatan per desa hanya untuk sebagian kejadian, terutama dari DIBI sejak 2021 dan berita.",
    "19.05": "Catatan per desa dari DIBI sejak 2021, berita, dan daftar rawan BPBD.",
    "19.04": "Catatan per desa per tahun dari Sikok Data BPBD, 2016–2024, ditambah berita.",
    "19.03": "Catatan paling sedikit. Kabupaten ini belum punya BPBD; DPRD baru menyetujui pembentukannya pada Desember 2026.",
    "19.02": "Catatan per desa dan RT untuk 2020–2022 dari Satu Data Belitung. Tahun 2023 belum ada datanya.",
    "19.06": "Data terbuka hanya berupa jumlah per tahun. Catatan per desa diambil dari DIBI, berita, dan Perda.",
}
KAB_NAME = {"19.01": "Bangka", "19.02": "Belitung", "19.03": "Bangka Selatan", "19.04": "Bangka Tengah", "19.05": "Bangka Barat", "19.06": "Belitung Timur", "19.71": "Kota Pangkalpinang"}


def rings(feature):
    return feature["geometry"]["rings"]


def geojson(features, props):
    return {
        "type": "FeatureCollection",
        "features": [{"type": "Feature", "id": i, "properties": props(f), "geometry": {"type": "Polygon" if len(rings(f)) == 1 else "MultiPolygon", "coordinates": rings(f) if len(rings(f)) == 1 else [[r] for r in rings(f)]}} for i, f in enumerate(features)],
    }


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    report = [f"# Data build report\n\nBuilt {date.today().isoformat()}.\n"]
    b = fetch.boundaries()
    desa_f = [f for f in b["desa"] if f["attributes"]["KDEPUM"].strip() and f["attributes"]["TIPADM"] in (1, 2)]
    kec_f = [f for f in b["kecamatan"] if f["attributes"]["KDCPUM"].strip()]
    gaz = ev.Gazetteer(desa_f, kec_f)
    desa_index = {f["attributes"]["KDEPUM"]: i + 1 for i, f in enumerate(desa_f)}

    raw_events = (
        ev.from_dibi(fetch.dibi_events(), gaz)
        + ev.from_pangkalpinang(fetch.pangkalpinang_events(), gaz)
        + ev.from_belitung(fetch.belitung_xlsx(), gaz)
        + ev.from_sikok(fetch.sikok_pages(), gaz)
        + ev.from_curated(gaz)
    )
    events = ev.merge(raw_events)
    rawan = ev.rawan(gaz)
    bmkg = ev.bmkg_history(gaz)

    stats = defaultdict(dict)
    hazard_ha = defaultdict(lambda: np.zeros(3))
    rob_scores = defaultdict(lambda: {"desa": set(), "ha": 0.0})
    kolong_count = defaultdict(int)
    overlays = {}
    lowland_by_t = {}
    dem_paths = fetch.dem_tiles()
    for island in fetch.ISLANDS:
        hazard, grid = geo.read_geotiff(fetch.hazard_index(island))
        labels = geo.rasterize(grid, [(desa_index[f["attributes"]["KDEPUM"]], rings(f)) for f in desa_f])
        land = labels > 0
        cls = np.where(hazard <= 0, 0, np.where(hazard <= 1 / 3, 1, np.where(hazard <= 2 / 3, 2, 3)))
        cls[~land] = 0
        px_ha = grid.pixel_ha()[:, None] * np.ones((1, grid.width))
        n = len(desa_f) + 1
        area = np.bincount(labels.ravel(), weights=px_ha.ravel(), minlength=n)
        per_class = [np.bincount(labels.ravel(), weights=(px_ha * (cls == c)).ravel(), minlength=n) for c in (1, 2, 3)]
        geo.write_png(OUT / f"hazard-{island}.png", cls, grid, {1: "#fed98e", 2: "#fe9929", 3: "#cc4c02"})
        overlays[f"hazard-{island}"] = grid.bounds()

        dem = geo.sample_tiles(dem_paths, grid)
        lowland = {}
        for t in ROB_THRESHOLDS_M:
            low = geo.connected_to_sea(land & (dem <= t), land)
            lowland[t] = low
            ids = np.unique(labels[low])
            rob_scores[t]["desa"] |= {desa_f[i - 1]["attributes"]["KDEPUM"] for i in ids if i}
            rob_scores[t]["ha"] += float((px_ha * low).sum())
        lowland_by_t[island] = (lowland, labels, px_ha, grid)

        for f in desa_f:
            i = desa_index[f["attributes"]["KDEPUM"]]
            if area[i] > 0:
                s = stats[f["attributes"]["KDEPUM"]]
                s["area_ha"] = round(float(area[i]), 1)
                s["hazard_pct"] = [round(100 * float(per_class[c][i]) / float(area[i])) for c in range(3)]
                hazard_ha[f["attributes"]["KDPKAB"]] += [float(per_class[c][i]) for c in range(3)]

        # Kolong: water most of the time, inland, not touching the sea, at least about 1 ha.
        kgrid = geo.Grid(100 + round((grid.west - 100) / 0.0005) * 0.0005, round(grid.north / 0.0005) * 0.0005, 0.0005, 0.0005, round(grid.width * grid.res_x / 0.0005), round(grid.height * grid.res_y / 0.0005))
        occ = geo.read_window(fetch.surface_water(), kgrid, 2)
        klabels = geo.rasterize(kgrid, [(desa_index[f["attributes"]["KDEPUM"]], rings(f)) for f in desa_f])
        kland = klabels > 0
        kolong, blobs = geo.isolated_from_sea((occ >= KOLONG_MIN_OCCURRENCE) & (occ <= 100) & kland, kland, min_px=4)
        geo.write_png(OUT / f"kolong-{island}.png", kolong.astype(np.uint8), kgrid, {1: "#0e7490"})
        overlays[f"kolong-{island}"] = kgrid.bounds()
        # Count each kolong once, in the desa holding most of its pixels.
        if blobs.max() > 0:
            ids = np.unique(blobs[blobs > 0])
            owner = ndimage.labeled_comprehension(klabels, blobs, ids, lambda v: np.bincount(v).argmax(), np.int32, 0)
            for o in owner:
                if o:
                    kolong_count[desa_f[o - 1]["attributes"]["KDEPUM"]] += 1

    rob_desa = {d for e in events if e["type"] == "rob" for d in e["desa"]}
    report.append("## Rob lowland threshold\n\nShare of desa with a recorded rob event that the lowland zone touches, and the land it flags.\n\n| Threshold | Rob desa covered | Desa flagged | Land flagged (ha) |\n| --- | --- | --- | --- |")
    for t in ROB_THRESHOLDS_M:
        hit = len(rob_desa & rob_scores[t]["desa"])
        report.append(f"| {t} m | {hit}/{len(rob_desa)} ({100 * hit // max(1, len(rob_desa))}%) | {len(rob_scores[t]['desa'])} | {rob_scores[t]['ha']:,.0f} |")
    allowed = [t for t in ROB_THRESHOLDS_M if rob_scores[t]["ha"] <= ROB_MAX_HA] or ROB_THRESHOLDS_M[:1]
    best_t = max(allowed, key=lambda t: (len(rob_desa & rob_scores[t]["desa"]), -t))
    missed = sorted(gaz.desa[[d["id"] for d in gaz.desa].index(x)]["name"] for x in rob_desa - rob_scores[best_t]["desa"])
    report.append(
        f"\nChosen threshold: **{best_t} m**, the one that covers the most desa with recorded rob while flagging under {ROB_MAX_HA:,} ha. "
        f"Copernicus DEM measures roofs and treetops, so built-up riverbanks such as central Pangkalpinang sit metres above their real ground and fall outside the zone. "
        f"Rob desa outside it: {', '.join(missed) or 'none'}.\n"
    )
    for island, (lowland, labels, px_ha, grid) in lowland_by_t.items():
        geo.write_png(OUT / f"lowland-{island}.png", lowland[best_t].astype(np.uint8), grid, {1: "#7c3aed"})
        overlays[f"lowland-{island}"] = grid.bounds()
        n = len(desa_f) + 1
        low_ha = np.bincount(labels.ravel(), weights=(px_ha * lowland[best_t]).ravel(), minlength=n)
        for f in desa_f:
            s = stats.get(f["attributes"]["KDEPUM"])
            if s and s.get("area_ha"):
                s["lowland_pct"] = round(100 * float(low_ha[desa_index[f["attributes"]["KDEPUM"]]]) / s["area_ha"])

    report.append("## Validation 1: hazard area against KRB 2022–2026\n\n| Kabupaten/kota | Ours (ha) | KRB (ha) | Difference |\n| --- | --- | --- | --- |")
    total = 0.0
    for kab, krb in KRB_HA.items():
        ours = hazard_ha[kab].sum()
        total += ours
        report.append(f"| {KAB_NAME[kab]} | {ours:,.0f} | {krb:,} | {100 * (ours - krb) / krb:+.1f}% |")
    report.append(f"| Province | {total:,.0f} | {sum(KRB_HA.values()):,} | {100 * (total - sum(KRB_HA.values())) / sum(KRB_HA.values()):+.1f}% |\n")

    per_year = defaultdict(lambda: defaultdict(int))
    for e in events:
        per_year[e["date"][:4]][e["kab"]] += 1
    dibi_ids = sum(1 for e in events if any(s["id"] == "dibi" for s in e["sources"]))
    report.append(f"## Validation 2: events\n\nDIBI flood records in the register: {dibi_ids} merged events from {sum(1 for e in raw_events if e['sources'][0]['id'] == 'dibi')} DIBI rows. 2018 per kabupaten in the register (BPBD Provinsi counted 29): " + ", ".join(f"{KAB_NAME[k]} {v}" for k, v in sorted(per_year["2018"].items())) + f", total {sum(per_year['2018'].values())}.\n")

    flagged = {d for d, s in stats.items() if (s.get("hazard_pct") or [0, 0, 0])[1:] != [0, 0] or s.get("lowland_pct")} | {d for e in events for d in e["desa"]}
    missing = [gaz.desa[[d["id"] for d in gaz.desa].index(x)]["name"] for x in rawan if x not in flagged]
    report.append(f"## Validation 3: flood-prone desa on a layer\n\n{len(rawan) - len(missing)} of {len(rawan)} desa on BPBD flood-prone lists appear on at least one layer. Missing: {', '.join(missing) or 'none'}.\n")
    rob_lowland = len(rob_desa & rob_scores[best_t]["desa"])
    report.append(f"## Validation 4: rob\n\n{rob_lowland} of {len(rob_desa)} desa with recorded rob touch the lowland zone at {best_t} m. All of them are in the *Pernah kena rob* layer by construction.\n")

    random.seed(7)
    sample = random.sample([e for e in raw_events if e["desa"] and e["sources"][0]["id"] != "bpbd-pangkalpinang"], 30)
    report.append("## Name matching sample\n\nRandom matches from free-text sources, for a hand check.\n\n| Source | Text | Matched desa |\n| --- | --- | --- |")
    by_id = {d["id"]: d["name"] for d in gaz.desa}
    for e in sample:
        report.append(f"| {e['sources'][0]['id']} | {e['place'][:70].replace('|', '/').replace(chr(10), ' ')} | {', '.join(by_id[d] for d in e['desa'])} |")
    report.append(f"\nUnmatched names: {len(gaz.misses)}. " + "; ".join(f"{m[3]} ({m[0]})" for m in gaz.misses))

    by_desa = defaultdict(list)
    for e in events:
        for d in e["desa"]:
            by_desa[d].append(e["id"])

    def desa_props(f):
        a = f["attributes"]
        es = [events[int(i[1:]) - 1] for i in by_desa.get(a["KDEPUM"], [])]
        return {
            "id": a["KDEPUM"],
            "name": a["NAMOBJ"],
            "kec": a["WADMKC"],
            "kab": a["KDPKAB"],
            "kelurahan": a["TIPADM"] == 2,
            "years": len({e["date"][:4] for e in es}),
            "rob": any(e["type"] == "rob" for e in es),
        }

    (OUT / "desa.geojson").write_text(json.dumps(geojson(desa_f, desa_props), separators=(",", ":")))
    (OUT / "kecamatan.geojson").write_text(
        json.dumps(geojson(kec_f, lambda f: {"id": f["attributes"]["KDCPUM"], "name": f["attributes"]["WADMKC"], "kab": f["attributes"]["KDPKAB"], "bmkg": bool(bmkg.get(f["attributes"]["KDCPUM"]))}), separators=(",", ":"))
    )
    details = {}
    for f in desa_f:
        a = f["attributes"]
        s = stats.get(a["KDEPUM"], {})
        details[a["KDEPUM"]] = {
            "name": a["NAMOBJ"],
            "kec": a["WADMKC"],
            "kecId": a["KDCPUM"],
            "kab": a["KDPKAB"],
            "kelurahan": a["TIPADM"] == 2,
            "people": a.get("PENDUDUK"),
            "areaHa": s.get("area_ha"),
            "hazardPct": s.get("hazard_pct"),
            "lowlandPct": s.get("lowland_pct", 0),
            "kolong": kolong_count.get(a["KDEPUM"], 0),
            "events": by_desa.get(a["KDEPUM"], []),
            "rawan": rawan.get(a["KDEPUM"], []),
            "bmkg": bmkg.get(a["KDCPUM"], []),
        }
    (OUT / "desa.json").write_text(json.dumps(details, separators=(",", ":"), ensure_ascii=False))
    slim = [{k: v for k, v in e.items() if v not in (None, "", [])} for e in events]
    (OUT / "events.json").write_text(json.dumps(slim, separators=(",", ":"), ensure_ascii=False))
    points = {"type": "FeatureCollection", "features": [{"type": "Feature", "properties": {"id": e["id"], "type": e["type"], "date": e["date"]}, "geometry": {"type": "Point", "coordinates": [e["lon"], e["lat"]]}} for e in events if e["lat"]]}
    (OUT / "event-points.geojson").write_text(json.dumps(points, separators=(",", ":")))
    meta = {
        "built": date.today().isoformat(),
        "overlays": overlays,
        "robThresholdM": best_t,
        "kabupaten": {k: {"name": KAB_NAME[k], "records": KAB_RECORDS[k]} for k in KAB_NAME},
        "sources": SOURCES,
    }
    (OUT / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1))
    REPORT.write_text("\n".join(report) + "\n")
    print("\n".join(report))
    print(f"\n{len(events)} events, {sum(1 for d in details.values() if d['events'])} desa with records, {sum(kolong_count.values())} kolong")


if __name__ == "__main__":
    main()
