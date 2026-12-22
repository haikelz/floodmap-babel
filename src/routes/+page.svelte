<script lang="ts">
  import FloodMap from "#lib/flood-map.svelte";
  import LayerPanel from "#lib/layer-panel.svelte";
  import PlaceCard from "#lib/place-card.svelte";
  import PlaceSearch from "#lib/place-search.svelte";
  import type {
    Desa,
    FloodEvent,
    Layers,
    Meta,
    RobWarning,
  } from "#lib/types.ts";
  import type { FeatureCollection } from "geojson";
  import { onMount } from "svelte";

  interface Data {
    meta: Meta;
    desa: Record<string, Desa>;
    events: FloodEvent[];
    desaGeo: FeatureCollection;
    kecGeo: FeatureCollection;
  }

  let data = $state<Data | null>(null);
  let failed = $state(false);
  let rob = $state<RobWarning | null>(null);
  let selected = $state<string | null>(null);
  let panelOpen = $state(false);
  let layers = $state<Layers>({
    hazard: true,
    events: true,
    lowland: false,
    bmkg: false,
    robEvents: false,
    kolong: false,
  });
  let year = $state("all");
  let kind = $state<"all" | "banjir" | "rob">("all");

  onMount(async () => {
    const get = (path: string) =>
      fetch(`/data/${path}`).then((r) =>
        r.ok ? r.json() : Promise.reject(r.status),
      );
    try {
      const [meta, desa, events, desaGeo, kecGeo] = await Promise.all([
        get("meta.json"),
        get("desa.json"),
        get("events.json"),
        get("desa.geojson"),
        get("kecamatan.geojson"),
      ]);
      data = { meta, desa, events, desaGeo, kecGeo };
    } catch {
      failed = true;
    }
    // The relay exists only on Cloudflare; locally there is simply no warning.
    const today = new Intl.DateTimeFormat("en-CA", {
      timeZone: "Asia/Jakarta",
    }).format(new Date());
    fetch("/api/rob")
      .then((r) => (r.ok ? r.json() : null))
      .then(
        (w: RobWarning | null) =>
          (rob = w?.kecamatan?.length && w.end >= today ? w : null),
      )
      .catch(() => {});
  });

  function togglePanel() {
    panelOpen = !panelOpen;
  }

  function closePanel() {
    panelOpen = false;
  }

  function closePlace() {
    selected = null;
  }

  const eventsById = $derived(
    new Map(data?.events.map((e) => [e.id, e]) ?? []),
  );
  const years = $derived(
    [...new Set(data?.events.map((e) => e.date.slice(0, 4)) ?? [])]
      .sort()
      .reverse(),
  );
  const eventDesa = $derived.by(() => {
    const ids = new Set<string>();
    for (const e of data?.events ?? []) {
      if (year !== "all" && !e.date.startsWith(year)) continue;
      if (kind !== "all" && (kind === "rob") !== (e.type === "rob")) continue;
      e.desa?.forEach((d) => ids.add(d));
    }
    return [...ids];
  });
  const bmkgKec = $derived.by(() => {
    const ids = new Set(rob?.kecamatan.map((k) => k.id));
    for (const f of data?.kecGeo.features ?? [])
      if (f.properties?.bmkg) ids.add(f.properties.id);
    return [...ids];
  });
  const place = $derived(selected && data ? data.desa[selected] : null);

  function select(id: string) {
    selected = id;
    panelOpen = false;
  }
</script>

<svelte:head>
  <title>Peta Banjir Bangka Belitung</title>
  <meta
    name="description"
    content="Cek apakah desa atau kelurahanmu di Bangka Belitung pernah banjir, jenis banjirnya, dan bulan apa biasanya terjadi."
  />
</svelte:head>

<main
  class="fixed inset-0 flex flex-col overflow-hidden bg-slate-100 text-slate-900"
>
  <div class="relative flex min-h-0 flex-1">
    {#if data}
      <FloodMap
        meta={data.meta}
        desaGeo={data.desaGeo}
        kecGeo={data.kecGeo}
        {layers}
        {eventDesa}
        {bmkgKec}
        {selected}
        onselect={select}
      />

      <div
        class="pointer-events-none absolute inset-x-0 top-0 z-20 flex flex-col gap-2 p-3 md:w-[420px]"
      >
        <div class="flex gap-2">
          <div class="flex-1">
            <PlaceSearch desa={data.desa} meta={data.meta} onselect={select} />
          </div>
          <button
            aria-expanded={panelOpen}
            onclick={togglePanel}
            class="pointer-events-auto rounded-xl border border-slate-300 bg-white px-3 text-sm font-medium shadow-lg hover:bg-slate-50"
          >
            Lapisan
          </button>
        </div>
        {#if panelOpen}
          <div class="max-h-[calc(100dvh-140px)]">
            <LayerPanel
              meta={data.meta}
              bind:layers
              bind:year
              bind:kind
              {years}
              onclose={closePanel}
            />
          </div>
        {/if}
      </div>

      {#if place && selected}
        <div
          class="pointer-events-none absolute inset-x-0 bottom-0 z-10 flex max-h-[62dvh] flex-col md:top-20 md:right-auto md:bottom-3 md:left-3 md:max-h-none md:w-[400px]"
        >
          {#key selected}
            <PlaceCard
              id={selected}
              desa={place}
              events={place.events
                .map((id) => eventsById.get(id)!)
                .filter(Boolean)}
              meta={data.meta}
              {rob}
              onclose={closePlace}
            />
          {/key}
        </div>
      {:else if !panelOpen}
        <p
          class="pointer-events-none absolute inset-x-3 bottom-8 mx-auto max-w-md rounded-xl bg-white/95 px-4 py-3 text-sm text-slate-700 shadow-lg md:right-auto md:left-3"
        >
          Ketuk desa di peta, atau cari namanya, untuk melihat catatan
          banjirnya.
        </p>
      {/if}
    {:else if failed}
      <p class="m-auto max-w-sm p-6 text-center text-slate-700">
        Data peta gagal dimuat. Periksa sambungan internet lalu muat ulang
        halaman.
      </p>
    {:else}
      <p class="m-auto p-6 text-slate-600">Memuat peta…</p>
    {/if}
  </div>

  <footer
    class="bg-slate-900 px-3 py-1.5 text-center text-[11px] leading-snug text-slate-100 {place
      ? 'hidden md:block'
      : ''}"
  >
    Bukan peringatan dini. Peta ini memuat catatan banjir yang lalu dan
    perkiraan bahaya. Kondisi terkini:
    <a
      class="underline"
      href="https://maritim.bmkg.go.id/cuaca/peringatan/banjir"
      target="_blank"
      rel="noopener"
    >
      BMKG
    </a>
    dan
    <a
      class="underline"
      href="https://bpbd.babelprov.go.id"
      target="_blank"
      rel="noopener"
    >
      BPBD Babel
    </a>.
  </footer>
</main>
