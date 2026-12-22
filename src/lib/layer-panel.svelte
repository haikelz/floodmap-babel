<script lang="ts">
  import { enter } from "./motion";
  import type { Layers, Meta } from "./types";

  interface Props {
    meta: Meta;
    layers: Layers;
    years: string[];
    year: string;
    kind: "all" | "banjir" | "rob";
    onclose: () => void;
  }

  let {
    meta,
    layers = $bindable(),
    years,
    year = $bindable(),
    kind = $bindable(),
    onclose,
  }: Props = $props();
</script>

{#snippet toggle(
  key: keyof Layers,
  label: string,
  swatch: string,
  detail: string,
)}
  <label class="flex cursor-pointer items-start gap-3 py-2">
    <input
      type="checkbox"
      bind:checked={layers[key]}
      class="mt-1 size-4 accent-slate-900"
    />
    <span
      class="mt-1 size-4 shrink-0 rounded-sm"
      style:background={swatch}
      aria-hidden="true"
    ></span>
    <span class="min-w-0">
      <span class="block text-sm font-medium text-slate-900">{label}</span>
      <span class="block text-xs text-slate-600">{detail}</span>
    </span>
  </label>
{/snippet}

<section
  {@attach enter("top")}
  class="pointer-events-auto max-h-full overflow-y-auto rounded-2xl bg-white p-4 shadow-2xl"
  aria-labelledby="layers-title"
>
  <div class="flex items-center justify-between">
    <h2 id="layers-title" class="text-base font-semibold text-slate-900">
      Lapisan peta
    </h2>
    <button
      onclick={onclose}
      class="rounded-full px-3 py-1 text-sm text-slate-600 hover:bg-slate-100"
    >
      Selesai
    </button>
  </div>

  <fieldset class="mt-3">
    <legend
      class="text-xs font-semibold tracking-wide text-slate-500 uppercase"
    >
      Bahaya
    </legend>
    {@render toggle(
      "hazard",
      "Bahaya banjir (BNPB)",
      "linear-gradient(90deg,#fed98e,#fe9929,#cc4c02)",
      "Rendah, sedang, tinggi. Untuk banjir dari hujan dan sungai.",
    )}
  </fieldset>

  <fieldset class="mt-3">
    <legend
      class="text-xs font-semibold tracking-wide text-slate-500 uppercase"
    >
      Kejadian
    </legend>
    {@render toggle(
      "events",
      "Kejadian banjir",
      "#1d4ed8",
      "Desa yang pernah tercatat banjir. Titik hanya ada di Pangkalpinang.",
    )}
    {#if layers.events}
      <div class="mb-2 ml-14 flex flex-wrap items-center gap-2">
        <label class="text-xs text-slate-700">
          Tahun
          <select
            bind:value={year}
            class="ml-1 rounded-md border border-slate-300 px-2 py-1 text-sm"
          >
            <option value="all">Semua</option>
            {#each years as y}<option value={y}>{y}</option>{/each}
          </select>
        </label>
        <div
          class="flex rounded-md border border-slate-300 text-xs"
          role="radiogroup"
          aria-label="Jenis banjir"
        >
          {#each [["all", "Semua"], ["banjir", "Banjir"], ["rob", "Rob"]] as [value, label]}
            <label
              class="cursor-pointer px-2 py-1 has-checked:bg-slate-900 has-checked:text-white"
            >
              <input
                type="radio"
                bind:group={kind}
                {value}
                class="sr-only"
              />{label}
            </label>
          {/each}
        </div>
      </div>
    {/if}
  </fieldset>

  <fieldset class="mt-3">
    <legend
      class="text-xs font-semibold tracking-wide text-slate-500 uppercase"
    >
      Rawan rob
    </legend>
    <p class="text-xs text-slate-600">
      Dilihat dari tiga sumber. Makin banyak sumber yang menandai satu tempat,
      makin kuat dugaannya.
    </p>
    {@render toggle(
      "robEvents",
      "Pernah kena rob",
      "#be185d",
      "Desa dengan catatan banjir rob.",
    )}
    {@render toggle(
      "bmkg",
      "Peringatan rob BMKG",
      "repeating-linear-gradient(90deg,#0369a1 0 6px,transparent 6px 9px)",
      "Kecamatan pesisir yang pernah atau sedang masuk peringatan rob BMKG.",
    )}
    {@render toggle(
      "lowland",
      "Dataran rendah pesisir",
      "#7c3aed",
      `Setinggi ${meta.robThresholdM} m atau kurang dan tersambung ke laut. Kurang tepat di kota dan hutan.`,
    )}
  </fieldset>

  <fieldset class="mt-3">
    <legend
      class="text-xs font-semibold tracking-wide text-slate-500 uppercase"
    >
      Lainnya
    </legend>
    {@render toggle(
      "kolong",
      "Kolong",
      "#0e7490",
      "Genangan bekas tambang dan danau yang terlihat dari satelit.",
    )}
  </fieldset>

  <p class="mt-3 text-xs text-slate-500">
    <a class="underline" href="/sumber">Sumber data dan cara pengolahan</a>
  </p>
</section>
