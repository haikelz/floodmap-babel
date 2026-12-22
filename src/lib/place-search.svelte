<script lang="ts">
  import { normalize } from "./format";
  import type { Desa, Meta } from "./types";

  interface Props {
    desa: Record<string, Desa>;
    meta: Meta;
    onselect: (id: string) => void;
  }

  let { desa, meta, onselect }: Props = $props();
  let query = $state("");
  let active = $state(0);

  const index = $derived(
    Object.entries(desa).map(([id, d]) => ({ id, d, key: normalize(d.name) })),
  );
  const results = $derived.by(() => {
    const q = normalize(query);
    if (q.length < 2) return [];
    const starts = index.filter((r) => r.key.startsWith(q));
    const contains = index.filter(
      (r) => !r.key.startsWith(q) && r.key.includes(q),
    );
    return [...starts, ...contains].slice(0, 8);
  });

  function choose(id: string) {
    onselect(id);
    query = "";
    active = 0;
  }

  function pick(e: PointerEvent, id: string) {
    e.preventDefault();
    choose(id);
  }

  function resetActive() {
    active = 0;
  }

  function onkeydown(e: KeyboardEvent) {
    if (!results.length) return;
    if (e.key === "ArrowDown") active = (active + 1) % results.length;
    else if (e.key === "ArrowUp")
      active = (active - 1 + results.length) % results.length;
    else if (e.key === "Enter") choose(results[active].id);
    else if (e.key === "Escape") query = "";
    else return;
    e.preventDefault();
  }
</script>

<div class="pointer-events-auto relative">
  <label for="search" class="sr-only">Cari desa atau kelurahan</label>
  <input
    id="search"
    type="search"
    bind:value={query}
    oninput={resetActive}
    {onkeydown}
    placeholder="Cari desa atau kelurahan"
    autocomplete="off"
    role="combobox"
    aria-expanded={results.length > 0}
    aria-controls="search-results"
    aria-activedescendant={results.length
      ? `result-${results[active].id}`
      : undefined}
    class="w-full rounded-xl border border-slate-300 bg-white px-4 py-3 text-base shadow-lg placeholder:text-slate-500 focus:border-slate-900 focus:outline-none"
  />
  {#if results.length}
    <ul
      id="search-results"
      role="listbox"
      class="absolute inset-x-0 top-full z-10 mt-1 overflow-hidden rounded-xl border border-slate-200 bg-white shadow-xl"
    >
      {#each results as r, i (r.id)}
        <li
          id="result-{r.id}"
          role="option"
          aria-selected={i === active}
          class="cursor-pointer px-4 py-2 {i === active ? 'bg-slate-100' : ''}"
          onpointerdown={(e) => pick(e, r.id)}
        >
          <span class="block font-medium text-slate-900">{r.d.name}</span>
          <span class="block text-xs text-slate-600">
            {r.d.kelurahan ? "Kelurahan" : "Desa"} · Kec. {r.d.kec}, {meta
              .kabupaten[r.d.kab].name}
          </span>
        </li>
      {/each}
    </ul>
  {:else if normalize(query).length >= 2}
    <p
      class="absolute inset-x-0 top-full mt-1 rounded-xl bg-white px-4 py-2 text-sm text-slate-600 shadow-xl"
    >
      Tidak ketemu. Coba tulis nama desanya saja, tanpa "Desa" atau "Kelurahan".
    </p>
  {/if}
</div>
