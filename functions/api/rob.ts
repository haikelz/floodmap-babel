/**
 * Relays BMKG's coastal flood (rob) warnings for Kepulauan Bangka Belitung.
 *
 * BMKG sends no CORS header and rejects requests without a browser user agent, so the site cannot
 * fetch it directly. This function fetches it, keeps province 19, and caches the result for an hour.
 *
 * With a KV namespace bound as ROB_HISTORY, it also keeps the last good copy (served when BMKG is
 * down) and one record per warning it has seen, under keys `warning:<start>`.
 */

interface KV {
  get(key: string): Promise<string | null>;
  put(key: string, value: string): Promise<void>;
}

interface Env {
  ROB_HISTORY?: KV;
}

interface Area {
  idkecamatan: string;
  kecamatan: string;
  kabkota: string;
}

const SOURCE =
  "https://dataweb.bmkg.go.id/maritim/fisp/api/warning/banjirrob/banjirrob_combine.json";
const UA =
  "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131 Safari/537.36";
const HOUR = 3600;

/** BMKG's 6-digit kecamatan IDs are Kemendagri codes without dots: 190501 is 19.05.01. */
const kemendagri = (id: string) =>
  `${id.slice(0, 2)}.${id.slice(2, 4)}.${id.slice(4, 6)}`;

async function fromBmkg() {
  const res = await fetch(SOURCE, {
    headers: { "User-Agent": UA, Accept: "application/json" },
  });
  if (!res.ok) throw new Error(`BMKG ${res.status}`);
  const raw = (await res.json()) as {
    validity: { start: string; end: string };
    daily_forecasts: { date: string; areas: Record<string, Area> }[];
  };
  const kecamatan = new Map<string, string>();
  const days = raw.daily_forecasts.map((d) => {
    const ids = Object.values(d.areas)
      .filter((a) => a.idkecamatan.startsWith("19"))
      .map((a) => {
        kecamatan.set(kemendagri(a.idkecamatan), a.kecamatan);
        return kemendagri(a.idkecamatan);
      });
    return { date: d.date, kecamatan: ids };
  });
  return {
    fetched: new Date().toISOString(),
    start: raw.validity.start,
    end: raw.validity.end,
    kecamatan: [...kecamatan].map(([id, name]) => ({ id, name })),
    days,
  };
}

const json = (body: unknown, maxAge: number) =>
  new Response(JSON.stringify(body), {
    headers: {
      "Content-Type": "application/json; charset=utf-8",
      "Access-Control-Allow-Origin": "*",
      "Cache-Control": `public, max-age=${maxAge}`,
    },
  });

export const onRequestGet = async ({
  request,
  env,
  waitUntil,
}: {
  request: Request;
  env: Env;
  waitUntil: (p: Promise<unknown>) => void;
}) => {
  const cache = (caches as unknown as { default: Cache }).default;
  const key = new Request(new URL("/api/rob", request.url).toString());
  const hit = await cache.match(key);
  if (hit) return hit;

  try {
    const warning = await fromBmkg();
    const res = json(warning, HOUR);
    waitUntil(cache.put(key, res.clone()));
    if (env.ROB_HISTORY) {
      waitUntil(env.ROB_HISTORY.put("last", JSON.stringify(warning)));
      if (warning.kecamatan.length)
        waitUntil(
          env.ROB_HISTORY.put(
            `warning:${warning.start}`,
            JSON.stringify(warning),
          ),
        );
    }
    return res;
  } catch {
    const last = await env.ROB_HISTORY?.get("last");
    if (last) return json({ ...JSON.parse(last), stale: true }, 300);
    return json({ error: "BMKG tidak bisa dihubungi" }, 60);
  }
};
