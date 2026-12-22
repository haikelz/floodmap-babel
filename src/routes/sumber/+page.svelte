<script lang="ts">
  import { formatDate } from "#lib/format.ts";
  import meta from "../../../static/data/meta.json";
</script>

<svelte:head>
  <title>Sumber data · Peta Banjir Bangka Belitung</title>
</svelte:head>

<main class="mx-auto max-w-2xl px-5 py-8 text-slate-800">
  <a href="/" class="text-sm text-blue-800 underline">Kembali ke peta</a>
  <h1 class="mt-4 text-2xl font-semibold text-slate-900">Sumber data</h1>
  <p class="mt-2">
    Semua isi peta berasal dari lembaga dan laporan di bawah ini. Kami tidak
    membuat perkiraan banjir sendiri. Data terakhir diolah {formatDate(
      meta.built,
    )}.
  </p>

  <h2 class="mt-8 text-lg font-semibold text-slate-900">
    Yang perlu diketahui
  </h2>
  <ul class="mt-2 list-disc space-y-2 pl-5">
    <li>
      Peta ini bukan peringatan dini. Untuk kondisi terkini, ikuti BMKG dan BPBD
      setempat.
    </li>
    <li>
      Peta bahaya BNPB hanya menghitung banjir dari hujan dan luapan sungai.
      Banjir rob dari air pasang tidak termasuk, jadi kami menampilkannya
      sebagai lapisan terpisah.
    </li>
    <li>
      Catatan banjir tiap kabupaten tidak sama lengkapnya. Desa tanpa catatan
      belum tentu aman: banyak banjir kecil tidak dilaporkan per desa.
    </li>
    <li>
      Lapisan dataran rendah pesisir memakai model ketinggian yang mengukur atap
      dan pucuk pohon. Di kota dan hutan, tanah yang sebenarnya lebih rendah
      dari yang terlihat, jadi lapisan ini sering melewatkan kawasan langganan
      rob di tengah kota.
    </li>
  </ul>

  <h2 class="mt-8 text-lg font-semibold text-slate-900">
    Kelengkapan catatan per kabupaten
  </h2>
  <dl class="mt-2 space-y-3">
    {#each Object.values(meta.kabupaten) as k}
      <div>
        <dt class="font-medium text-slate-900">{k.name}</dt>
        <dd class="text-sm">{k.records}</dd>
      </div>
    {/each}
  </dl>

  <h2 class="mt-8 text-lg font-semibold text-slate-900">Daftar sumber</h2>
  <ul class="mt-2 space-y-4">
    {#each meta.sources as s}
      <li
        id={s.id}
        class="scroll-mt-4 rounded-xl border border-slate-200 p-4 target:border-blue-700 target:bg-blue-50"
      >
        <p class="font-medium text-slate-900">
          {#if s.url}<a
              class="underline"
              href={s.url}
              target="_blank"
              rel="noopener"
            >
              {s.title}
            </a>{:else}{s.title}{/if}
        </p>
        <p class="text-sm text-slate-600">{s.publisher}</p>
        <p class="mt-1 text-sm">{s.detail}</p>
      </li>
    {/each}
  </ul>

  <p class="mt-8 text-sm text-slate-600">
    Peta dasar © <a
      class="underline"
      href="https://openfreemap.org"
      target="_blank"
      rel="noopener"
    >
      OpenFreeMap
    </a>
    dan
    <a
      class="underline"
      href="https://www.openstreetmap.org/copyright"
      target="_blank"
      rel="noopener"
    >
      kontributor OpenStreetMap
    </a>.
  </p>
</main>
