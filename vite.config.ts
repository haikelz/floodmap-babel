import adapter from "@sveltejs/adapter-static";
import tailwindcss from "@tailwindcss/vite";
import { withPwa } from "@vite-pwa/sveltekit";
import { defineConfig } from "vite";

const THEME = "#0f172a";

export default defineConfig({
  plugins: [
    tailwindcss(),
    withPwa(
      {
        compilerOptions: {
          // Force runes mode for the project, except for libraries. Can be removed in svelte 6.
          runes: ({ filename }) =>
            filename.split(/[/\\]/).includes("node_modules") ? undefined : true,
        },
        adapter: adapter({ fallback: "404.html" }),
      },
      {
        strategies: "generateSW",
        registerType: "autoUpdate",
        injectRegister: false,
        // The MapLibre bundle and its worker are each over the 2 MiB default.
        maximumFileSizeToCacheInBytes: 4 * 1024 * 1024,
        manifest: {
          name: "Peta Banjir Bangka Belitung",
          short_name: "Banjir Babel",
          description:
            "Cek apakah desa atau kelurahanmu di Bangka Belitung pernah banjir, jenis banjirnya, dan bulan apa biasanya terjadi.",
          lang: "id",
          start_url: "/",
          scope: "/",
          display: "standalone",
          orientation: "portrait",
          theme_color: THEME,
          background_color: "#f1f5f9",
          icons: [
            { src: "/icons/icon-192.png", sizes: "192x192", type: "image/png" },
            { src: "/icons/icon-512.png", sizes: "512x512", type: "image/png" },
            {
              src: "/icons/maskable-512.png",
              sizes: "512x512",
              type: "image/png",
              purpose: "maskable",
            },
          ],
        },
        generateSW: {
          // Precache the app shell, MapLibre's worker (.mjs), and every map layer, so the map opens offline.
          globPatterns: [
            "client/**/*.{js,mjs,css,ico,png,svg,webp,webmanifest,json,geojson}",
            "prerendered/**/*.{html,json}",
          ],
          runtimeCaching: [
            {
              // Basemap tiles, fonts, and sprites: keep what people have already viewed.
              urlPattern: ({ url }) =>
                url.origin === "https://tiles.openfreemap.org",
              handler: "StaleWhileRevalidate",
              options: {
                cacheName: "basemap",
                expiration: {
                  maxEntries: 2000,
                  maxAgeSeconds: 60 * 60 * 24 * 30,
                },
                cacheableResponse: { statuses: [0, 200] },
              },
            },
            {
              // BMKG rob warning: always try the network; fall back to the last copy offline.
              urlPattern: ({ url }) => url.pathname === "/api/rob",
              handler: "NetworkFirst",
              options: {
                cacheName: "bmkg-rob",
                networkTimeoutSeconds: 5,
                expiration: { maxEntries: 1 },
              },
            },
          ],
        },
      },
    ),
  ],
});
