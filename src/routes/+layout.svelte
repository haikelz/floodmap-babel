<script lang="ts">
  import { onMount } from "svelte";
  import { pwaInfo } from "virtual:pwa-info";
  import type { LayoutProps } from "./$types";
  import "./layout.css";

  let { children }: LayoutProps = $props();
  let offlineReady = $state(false);

  onMount(async () => {
    if (!pwaInfo) return;

    const { registerSW } = await import("virtual:pwa-register");
    registerSW({
      immediate: true,
      onOfflineReady() {
        offlineReady = true;
        setTimeout(dismiss, 6000);
      },
    });
  });

  function dismiss() {
    offlineReady = false;
  }
</script>

{@render children()}

{#if offlineReady}
  <div
    role="status"
    class="fixed inset-x-3 bottom-3 z-20 mx-auto flex max-w-sm items-center gap-3 rounded-xl bg-slate-900 px-4 py-3 text-sm text-white shadow-xl"
  >
    <p class="flex-1">
      Peta sudah tersimpan. Sekarang bisa dibuka tanpa internet.
    </p>
    <button
      class="rounded-md px-2 py-1 font-medium hover:bg-white/10"
      onclick={dismiss}
    >
      Oke
    </button>
  </div>
{/if}
