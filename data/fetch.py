"""Downloads every raw source once into data/raw/ and reuses the cached copy afterwards.

Delete a file under data/raw/ to fetch it again.
"""

import json
import re
import time
import urllib.parse
import urllib.request
from pathlib import Path

RAW = Path(__file__).parent / "raw"
UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131 Safari/537.36"
INARISK = "https://gis.bnpb.go.id/server/rest/services/inarisk"
PROVINCE = "Kepulauan Bangka Belitung"

# West, south, east, north of each island group, in degrees.
ISLANDS = {
    "bangka": (105.08, -3.16, 107.50, -1.47),
    "belitung": (107.08, -3.83, 108.90, -2.47),
}


def get(url: str, path: Path, data: bytes | None = None, insecure: bool = False) -> Path:
    if path.exists() and path.stat().st_size > 0:
        return path
    path.parent.mkdir(parents=True, exist_ok=True)
    req = urllib.request.Request(url, data=data, headers={"User-Agent": UA})
    ctx = None
    if insecure:
        import ssl

        ctx = ssl._create_unverified_context()
    for attempt in range(4):
        try:
            with urllib.request.urlopen(req, timeout=180, context=ctx) as r:
                path.write_bytes(r.read())
            return path
        except Exception as e:  # network sources here fail transiently
            if attempt == 3:
                raise RuntimeError(f"fetch failed: {url}: {e}") from e
            time.sleep(5 * 2**attempt)
    return path


def get_json(url: str, path: Path, **kw):
    return json.loads(get(url, path, **kw).read_text())


def boundaries() -> dict[str, list]:
    """Kabupaten (2), kecamatan (3) and desa (4) polygons from BNPB, simplified to about 20 m."""
    out = {}
    for layer, name in [(2, "kabupaten"), (3, "kecamatan"), (4, "desa")]:
        q = urllib.parse.urlencode(
            {
                "where": f"WADMPR='{PROVINCE}'",
                "outFields": "*",
                "returnGeometry": "true",
                "outSR": "4326",
                "maxAllowableOffset": "0.0002",
                "geometryPrecision": "5",
                "f": "json",
            }
        )
        d = get_json(f"{INARISK}/batas_administrasi/MapServer/{layer}/query?{q}", RAW / f"bnpb_{name}.json")
        out[name] = d["features"]
    return out


def hazard_index(island: str) -> Path:
    """InaRISK flood hazard index (0-1) as a float GeoTIFF in EPSG:4326 at about 100 m."""
    w, s, e, n = ISLANDS[island]
    width = round((e - w) / 0.0009)
    height = round((n - s) / 0.0009)
    q = urllib.parse.urlencode(
        {
            "bbox": f"{w},{s},{e},{n}",
            "bboxSR": "4326",
            "imageSR": "4326",
            "size": f"{width},{height}",
            "format": "tiff",
            "pixelType": "F32",
            "interpolation": "RSP_NearestNeighbor",
            "f": "json",
        }
    )
    path = RAW / f"hazard_{island}.tif"
    if not path.exists():
        meta = json.loads(get(f"{INARISK}/INDEKS_BAHAYA_BANJIR/ImageServer/exportImage?{q}", RAW / f"hazard_{island}.json").read_text())
        (RAW / f"hazard_{island}.json").unlink()
        get(meta["href"], path)
    return path


def dibi_events() -> list[dict]:
    """Every DIBI disaster record for the province, from BNPB's geoportal API."""
    rows, page = [], 1
    while True:
        url = f"https://gis.bnpb.go.id/api/v1/disasters?from=2010-01-01&to=2026-12-31&per_page=100&page={page}&province=19"
        d = get_json(url, RAW / "dibi" / f"page_{page}.json")
        rows += d["data"]
        if page >= d["meta"]["total_pages"]:
            return rows
        page += 1


def pangkalpinang_events() -> list[dict]:
    """BPBD Kota Pangkalpinang event list, plus the detail page of each flood event."""
    import html as htmllib

    base = "https://bpbd.pangkalpinangkota.go.id/index.php/info-bencana"
    cell = lambda c: htmllib.unescape(re.sub(r"<[^>]+>", "", c)).strip()
    rows, offset = [], 0
    while True:
        t = get(f"{base}?per_page=20&page={offset}", RAW / "bpbd_pkp" / f"list_{offset}.html").read_text(errors="ignore")
        found = 0
        for tr in re.findall(r"<tr.*?</tr>", t, re.S):
            ids = re.findall(r"detil/(\d+)", tr)
            cells = [cell(c) for c in re.findall(r"<td[^>]*>(.*?)</td>", tr, re.S)]
            if ids and len(cells) >= 7:
                found += 1
                rows.append({"id": int(ids[0]), "name": cells[1], "cause": cells[3], "kecamatan": cells[4], "kelurahan": cells[5], "when": cells[6]})
        if not found:
            break
        offset += 20
    events = []
    for r in {r["id"]: r for r in rows}.values():
        if not re.search(r"(?i)banjir|rob|genang", r["name"] + " " + r["cause"]):
            continue
        t = get(f"{base}/detil/{r['id']}", RAW / "bpbd_pkp" / f"detil_{r['id']}.html").read_text(errors="ignore")
        cells = [cell(c) for c in re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", t, re.S)]
        fields = dict(zip(cells[::2], cells[1::2]))
        coord = re.search(r"(-[23]\.\d{4,})\s*,\s*(10[5-9]\.\d{4,})", t)
        r["chronology"] = fields.get("Kronologi Kejadian", "")
        r["lat"], r["lon"] = (float(coord.group(1)), float(coord.group(2))) if coord else (None, None)
        r["url"] = f"{base}/detil/{r['id']}"
        events.append(r)
    return events


BELITUNG_XLSX = {
    2020: "https://data.belitung.go.id/dataset/1ffc55bf-f722-4214-bfdd-6d0fa22badf9/resource/5ec22ac7-32a1-45a0-a2c4-3f93f4e3a5d2/download/data-kejadian-bencana-dan-evakuasi-di-kabupaten-belitung-tahun-2020.xlsx",
    2021: "https://data.belitung.go.id/dataset/47881e72-e2a5-4cc1-b254-d71d10fd6517/resource/3e8a9112-1481-418b-851a-9ad4c8e18538/download/data-korban-terdampak-dan-evakuasi-bencana-banjir-di-kabupaten-belitung-tahun-2021.xlsx",
    2022: "https://data.belitung.go.id/dataset/c6d24c56-6dc3-4d62-93ef-1bae87ad273e/resource/5a01b2a9-2335-4af0-9041-929f110247cf/download/data-bencana-alam-wilayah-belitung-2022.xlsx",
}


def belitung_xlsx() -> dict[int, Path]:
    return {y: get(u, RAW / "belitung" / f"{y}.xlsx") for y, u in BELITUNG_XLSX.items()}


SIKOK = "https://sikokdata.bangkatengahkab.go.id/detail/WAJIB%20PELAYANAN%20DASAR/KETENTERAMAN,%20KETERTIBAN%20UMUM%20DAN%20PERLINDUNGAN%20MASYARAKAT/Bencana%20Alam/{hi}/{lo}"


def sikok_pages() -> list[tuple[str, Path]]:
    out = []
    for hi, lo in [(2020, 2016), (2025, 2021)]:
        url = SIKOK.format(hi=hi, lo=lo)
        out.append((url, get(url, RAW / "bateng" / f"sikok_{lo}_{hi}.html", insecure=True)))
    return out


def dem_tiles() -> list[Path]:
    """Copernicus GLO-90 DEM tiles covering both islands. A tile named S03 spans 3°S to 2°S."""
    paths = []
    for lat in (2, 3, 4):
        for lon in range(105, 109):
            name = f"Copernicus_DSM_COG_30_S{lat:02d}_00_E{lon:03d}_00_DEM"
            path = RAW / "dem" / f"{name}.tif"
            try:
                paths.append(get(f"https://copernicus-dem-90m.s3.amazonaws.com/{name}/{name}.tif", path))
            except RuntimeError:
                pass  # all-ocean tiles do not exist
    return paths


def surface_water() -> Path:
    """JRC Global Surface Water occurrence 1984-2021, tile 100E-110E, 0-10S, 30 m."""
    return get(
        "https://storage.googleapis.com/global-surface-water/downloads2021/occurrence/occurrence_100E_0Nv1_4_2021.tif",
        RAW / "gsw_occurrence_100E_0N.tif",
    )

