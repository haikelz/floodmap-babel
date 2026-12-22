<script lang="ts">
  import {
    MONTHS,
    TYPE_LABEL,
    byDateDesc,
    formatDate,
    formatNumber,
    formatRange,
    impact,
    sourceLabel,
  } from "./format";
  import { enter, grow } from "./motion";
  import type { Desa, FloodEvent, Meta, RobWarning } from "./types";

  interface Props {
    id: string;
    desa: Desa;
    events: FloodEvent[];
    meta: Meta;
    rob: RobWarning | null;
    onclose: () => void;
  }

  let { id, desa, events, meta, rob, onclose }: Props = $props();
  let showAll = $state(false);

  const kind = $derived(desa.kelurahan ? "Kelurahan" : "Desa");
  const kab = $derived(meta.kabupaten[desa.kab]);
  const sorted = $derived([...events].sort(byDateDesc));
  const latest = $derived(sorted[0]);
  const years = $derived(new Set(events.map((e) => e.date.slice(0, 4))));
  const firstYear = $derived([...years].sort()[0]);
  const types = $derived([...new Set(events.map((e) => e.type))]);
  const dated = $derived(events.filter((e) => e.date.length === 10));
  const perMonth = $derived(
    MONTHS.map(
      (_, m) =>
        dated.filter((e) => Number(e.date.slice(5, 7)) === m + 1).length,
    ),
  );
  const peak = $derived(Math.max(1, ...perMonth));
  const warning = $derived(
    rob?.kecamatan.some((k) => k.id === desa.kecId) ? rob : null,
  );
  const robRawan = $derived(desa.rawan.filter((r) => r.type === "rob"));
  const banjirRawan = $derived(desa.rawan.filter((r) => r.type !== "rob"));
  const hazard = $derived(desa.hazardPct ?? [0, 0, 0]);

  function toggleAll() {
    showAll = !showAll;
  }

  function fetchedAt(iso: string) {
    return new Intl.DateTimeFormat("id-ID", {
      day: "numeric",
      hour: "2-digit",
      minute: "2-digit",
      month: "long",
      timeZone: "Asia/Jakarta",
    }).format(new Date(iso));
  }
</script>

<section
  {@attach enter(
    window.matchMedia("(min-width: 768px)").matches ? "left" : "bottom",
  )}
  class="pointer-events-auto flex max-h-full flex-col overflow-hidden rounded-t-2xl bg-white shadow-2xl md:rounded-2xl"
  aria-labelledby="place-title"
>
  <header
    class="flex items-start gap-3 border-b border-slate-200 px-5 pt-4 pb-3"
  >
    <div class="min-w-0 flex-1">
      <p class="text-xs font-medium tracking-wide text-slate-500 uppercase">
        {kind}
      </p>
      <h2
        id="place-title"
        class="text-xl leading-tight font-semibold text-slate-900"
      >
        {desa.name}
      </h2>
      <p class="text-sm text-slate-600">Kec. {desa.kec}, {kab.name}</p>
    </div>
    <button
      onclick={onclose}
      class="-mr-2 rounded-full p-2 text-slate-500 hover:bg-slate-100 hover:text-slate-900 focus-visible:outline-2 focus-visible:outline-slate-900"
      aria-label="Tutup"
    >
      <svg viewBox="0 0 20 20" class="size-5" aria-hidden="true">
        <path
          d="M5 5l10 10M15 5L5 15"
          stroke="currentColor"
          stroke-width="2"
          stroke-linecap="round"
        />
      </svg>
    </button>
  </header>

  <div class="overflow-y-auto overscroll-contain px-5 pb-6">
    {#if warning}
      <div
        class="mt-4 rounded-xl border border-sky-300 bg-sky-50 p-3 text-sm text-sky-950"
        role="status"
      >
        <p class="font-semibold">
          BMKG: potensi banjir rob {formatRange(warning.start, warning.end)} di pesisir
          {desa.kec}.
        </p>
        <p class="mt-1 text-sky-900">
          Diambil {fetchedAt(warning.fetched)} WIB{warning.stale
            ? ", saat situs BMKG tidak bisa dihubungi"
            : ""}.
          <a
            class="underline"
            href="https://maritim.bmkg.go.id/cuaca/peringatan/banjir"
            target="_blank"
            rel="noopener"
          >
            Lihat di BMKG
          </a>
        </p>
      </div>
    {/if}

    <div class="mt-4">
      <h3 class="text-sm font-semibold text-slate-900">Catatan banjir</h3>
      {#if latest}
        <p class="mt-1 text-sm text-slate-700">
          Tercatat banjir di {years.size} tahun berbeda{years.size > 1
            ? ` sejak ${firstYear}`
            : ""}.
          {#if types.length}Jenisnya: {types
              .map((t) => TYPE_LABEL[t])
              .join(" dan ")}.{/if}
        </p>
        <div class="mt-3 rounded-xl bg-slate-50 p-3">
          <p class="text-xs text-slate-500">Terakhir tercatat</p>
          <p class="font-semibold text-slate-900">
            {formatDate(latest.date)}, {TYPE_LABEL[latest.type]}
          </p>
          {#if impact(latest)}<p class="text-sm text-slate-700">
              {impact(latest)}
            </p>{/if}
          <p class="mt-1 text-xs text-slate-500">
            Sumber:
            {#each latest.sources as s, i}{i ? ", " : ""}<a
                class="underline"
                href={s.url}
                target="_blank"
                rel="noopener"
              >
                {sourceLabel(s, meta)}
              </a>{/each}
          </p>
        </div>
      {:else}
        <p class="mt-1 text-sm text-slate-700">
          Belum ada catatan banjir untuk {kind.toLowerCase()} ini. Itu belum tentu
          berarti aman: banyak banjir kecil tidak dilaporkan sampai tingkat desa.
        </p>
      {/if}
    </div>

    {#if dated.length}
      <div class="mt-5">
        <h3 class="text-sm font-semibold text-slate-900">Bulan kejadian</h3>
        <ol
          class="mt-2 grid grid-cols-12 gap-1"
          aria-label="Jumlah kejadian per bulan"
        >
          {#each MONTHS as m, i}
            <li class="flex flex-col items-center gap-1">
              <span
                class="h-8 w-full rounded-sm"
                style:background-color={perMonth[i]
                  ? `rgba(29, 78, 216, ${0.25 + (0.75 * perMonth[i]) / peak})`
                  : "#e2e8f0"}
                aria-hidden="true"
              ></span>
              <span class="text-[10px] text-slate-600">{m}</span>
              <span class="sr-only">{m}: {perMonth[i]} kejadian</span>
            </li>
          {/each}
        </ol>
        <p class="mt-1 text-xs text-slate-500">
          Dari {dated.length} kejadian yang tanggalnya tercatat. Warna lebih gelap
          berarti lebih sering.
        </p>
      </div>
    {/if}

    {#if robRawan.length || banjirRawan.length}
      <ul class="mt-5 space-y-2 text-sm text-slate-700">
        {#each [...robRawan, ...banjirRawan] as r}
          <li>
            Masuk daftar titik rawan {TYPE_LABEL[r.type]}:
            <a class="underline" href={r.url} target="_blank" rel="noopener">
              {r.title}
            </a>
          </li>
        {/each}
      </ul>
    {/if}

    {#if desa.hazardPct}
      <div class="mt-5">
        <h3 class="text-sm font-semibold text-slate-900">
          Bahaya banjir menurut BNPB
        </h3>
        <div
          class="mt-2 flex h-3 overflow-hidden rounded-full bg-slate-200"
          aria-hidden="true"
        >
          <span
            {@attach grow}
            class="origin-left"
            style:width="{hazard[2]}%"
            style:background="#cc4c02"
          ></span>
          <span
            {@attach grow}
            class="origin-left"
            style:width="{hazard[1]}%"
            style:background="#fe9929"
          ></span>
          <span
            {@attach grow}
            class="origin-left"
            style:width="{hazard[0]}%"
            style:background="#fed98e"
          ></span>
        </div>
        <p class="mt-1 text-sm text-slate-700">
          Tinggi {hazard[2]}% · sedang {hazard[1]}% · rendah {hazard[0]}% dari
          luas wilayah.
        </p>
        <p class="mt-1 text-xs text-slate-500">
          Perkiraan untuk banjir dari hujan dan luapan sungai. Banjir rob tidak
          dihitung.
          <a class="underline" href="/sumber#inarisk-hazard">Sumber</a>
        </p>
      </div>
    {/if}

    {#if desa.lowlandPct || desa.kolong}
      <ul class="mt-5 space-y-2 text-sm text-slate-700">
        {#if desa.lowlandPct}
          <li>
            {desa.lowlandPct}% wilayahnya dataran rendah yang tersambung ke laut
            atau sungai pasang, setinggi {meta.robThresholdM} m atau kurang.
            <a
              class="text-xs text-slate-500 underline"
              href="/sumber#copernicus-dem"
            >
              Cara hitung
            </a>
          </li>
        {/if}
        {#if desa.kolong}
          <li>
            {desa.kolong} kolong terlihat dari citra satelit.
            <a class="text-xs text-slate-500 underline" href="/sumber#jrc-gsw">
              Sumber
            </a>
          </li>
        {/if}
      </ul>
    {/if}

    {#if !warning && desa.bmkg.length}
      <p class="mt-5 text-sm text-slate-700">
        BMKG pernah memperingatkan potensi rob di pesisir {desa.kec}, terakhir {formatRange(
          desa.bmkg.at(-1)!.start,
          desa.bmkg.at(-1)!.end,
        )}.
      </p>
    {/if}

    <div class="mt-5 rounded-xl border border-slate-200 p-3">
      <h3 class="text-xs font-semibold text-slate-700">
        Kelengkapan catatan di {kab.name}
      </h3>
      <p class="mt-1 text-xs text-slate-600">{kab.records}</p>
    </div>

    {#if sorted.length > 1}
      <div class="mt-5">
        <button
          class="text-sm font-medium text-blue-800 underline"
          aria-expanded={showAll}
          aria-controls="all-events-{id}"
          onclick={toggleAll}
        >
          {showAll ? "Sembunyikan" : `Lihat semua catatan (${sorted.length})`}
        </button>
        {#if showAll}
          <ol id="all-events-{id}" class="mt-3 space-y-3">
            {#each sorted as e (e.id)}
              <li
                class="border-l-2 pl-3 text-sm {e.type === 'rob'
                  ? 'border-pink-700'
                  : 'border-blue-700'}"
              >
                <p class="font-medium text-slate-900">
                  {formatDate(e.date)}, {TYPE_LABEL[e.type]}
                </p>
                {#if impact(e)}<p class="text-slate-700">{impact(e)}</p>{/if}
                {#if e.note}<p class="text-slate-600">{e.note}</p>{/if}
                <p class="text-xs text-slate-500">
                  {#each e.sources as s, i}{i ? ", " : ""}<a
                      class="underline"
                      href={s.url}
                      target="_blank"
                      rel="noopener"
                    >
                      {sourceLabel(s, meta)}
                    </a>{/each}
                </p>
              </li>
            {/each}
          </ol>
        {/if}
      </div>
    {/if}

    {#if desa.people}
      <p class="mt-5 text-xs text-slate-500">
        Penduduk: {formatNumber(desa.people)} jiwa (data BNPB).
      </p>
    {/if}
  </div>
</section>
