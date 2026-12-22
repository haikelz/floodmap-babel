<script lang="ts">
  import type { FeatureCollection, MultiPolygon, Polygon } from "geojson";
  import {
    GeolocateControl,
    LngLatBounds,
    Map as MLMap,
    NavigationControl,
    setWorkerUrl,
  } from "maplibre-gl";
  import type {
    ExpressionSpecification,
    FilterSpecification,
  } from "maplibre-gl";
  import workerUrl from "maplibre-gl/dist/maplibre-gl-worker.mjs?url";
  import "maplibre-gl/dist/maplibre-gl.css";
  import { onMount } from "svelte";
  import type { Layers, Meta } from "./types";

  interface Props {
    meta: Meta;
    desaGeo: FeatureCollection;
    kecGeo: FeatureCollection;
    layers: Layers;
    /** Desa IDs that match the current event filter. */
    eventDesa: string[];
    /** Kecamatan IDs with a BMKG rob warning on record or active now. */
    bmkgKec: string[];
    selected: string | null;
    onselect: (id: string) => void;
  }

  let {
    meta,
    desaGeo,
    kecGeo,
    layers,
    eventDesa,
    bmkgKec,
    selected,
    onselect,
  }: Props = $props();

  const BASEMAP = "https://tiles.openfreemap.org/styles/positron";
  const PROVINCE: [[number, number], [number, number]] = [
    [105.08, -3.83],
    [108.9, -1.47],
  ];

  let container: HTMLDivElement;
  let map: MLMap | undefined;
  let ready = $state(false);

  /** Map layer IDs that each toggle in the layer panel controls. */
  const GROUPS: Record<keyof Layers, string[]> = {
    hazard: ["hazard-bangka", "hazard-belitung"],
    events: ["desa-events", "desa-events-line", "event-points"],
    lowland: ["lowland-bangka", "lowland-belitung"],
    bmkg: ["kec-bmkg"],
    robEvents: ["desa-rob"],
    kolong: ["kolong-bangka", "kolong-belitung"],
  };

  const HAZARD_OPACITY: ExpressionSpecification = [
    "interpolate",
    ["linear"],
    ["zoom"],
    9,
    0.7,
    13,
    0.35,
  ];

  function addImage(
    m: MLMap,
    id: string,
    opacity: number | ExpressionSpecification,
  ) {
    const [w, s, e, n] = meta.overlays[id];
    m.addSource(id, {
      type: "image",
      url: `/data/${id}.png`,
      coordinates: [
        [w, n],
        [e, n],
        [e, s],
        [w, s],
      ],
    });
    m.addLayer({
      id,
      type: "raster",
      source: id,
      paint: { "raster-opacity": opacity, "raster-resampling": "nearest" },
    });
  }

  function addLayers(m: MLMap) {
    addImage(m, "hazard-bangka", HAZARD_OPACITY);
    addImage(m, "hazard-belitung", HAZARD_OPACITY);
    addImage(m, "lowland-bangka", 0.75);
    addImage(m, "lowland-belitung", 0.75);
    addImage(m, "kolong-bangka", 0.95);
    addImage(m, "kolong-belitung", 0.95);

    m.addSource("desa", { type: "geojson", data: desaGeo, promoteId: "id" });
    m.addSource("kecamatan", {
      type: "geojson",
      data: kecGeo,
      promoteId: "id",
    });
    m.addSource("points", {
      type: "geojson",
      data: "/data/event-points.geojson",
    });

    m.addLayer({
      id: "desa-hit",
      type: "fill",
      source: "desa",
      paint: { "fill-color": "#000", "fill-opacity": 0 },
    });
    m.addLayer({
      id: "desa-events",
      type: "fill",
      source: "desa",
      filter: ["in", ["get", "id"], ["literal", []]],
      paint: { "fill-color": "#1d4ed8", "fill-opacity": 0.28 },
    });
    m.addLayer({
      id: "desa-events-line",
      type: "line",
      source: "desa",
      filter: ["in", ["get", "id"], ["literal", []]],
      paint: { "line-color": "#1d4ed8", "line-width": 1.2 },
    });
    m.addLayer({
      id: "desa-rob",
      type: "fill",
      source: "desa",
      filter: ["==", ["get", "rob"], true],
      paint: {
        "fill-color": "#be185d",
        "fill-opacity": 0.4,
        "fill-outline-color": "#be185d",
      },
    });
    m.addLayer({
      id: "kec-bmkg",
      type: "line",
      source: "kecamatan",
      filter: ["in", ["get", "id"], ["literal", []]],
      paint: {
        "line-color": "#0369a1",
        "line-width": 2.5,
        "line-dasharray": [2, 1.5],
      },
    });
    m.addLayer({
      id: "desa-line",
      type: "line",
      source: "desa",
      minzoom: 9,
      paint: {
        "line-color": "#64748b",
        "line-width": 0.5,
        "line-opacity": 0.6,
      },
    });
    m.addLayer({
      id: "event-points",
      type: "circle",
      source: "points",
      minzoom: 10,
      paint: {
        "circle-radius": 4,
        "circle-color": ["match", ["get", "type"], "rob", "#be185d", "#1d4ed8"],
        "circle-stroke-color": "#fff",
        "circle-stroke-width": 1,
      },
    });
    m.addLayer({
      id: "desa-selected",
      type: "line",
      source: "desa",
      filter: ["==", ["get", "id"], ""],
      paint: { "line-color": "#0f172a", "line-width": 3 },
    });

    m.on("click", "desa-hit", (e) => {
      const id = e.features?.[0]?.properties?.id;
      if (id) onselect(id);
    });
    m.on(
      "mouseenter",
      "desa-hit",
      () => (m.getCanvas().style.cursor = "pointer"),
    );
    m.on("mouseleave", "desa-hit", () => (m.getCanvas().style.cursor = ""));
  }

  onMount(() => {
    // Vite bundles MapLibre into the app chunk, so its worker is not next to it; point to the emitted file.
    setWorkerUrl(workerUrl);
    const m = new MLMap({
      container,
      style: BASEMAP,
      bounds: PROVINCE,
      maxBounds: [
        [101, -9],
        [113, 3],
      ],
      attributionControl: { compact: true },
      dragRotate: false,
      pitchWithRotate: false,
    });
    m.touchZoomRotate.disableRotation();
    m.addControl(new NavigationControl({ showCompass: false }), "top-right");
    m.addControl(
      new GeolocateControl({ positionOptions: { enableHighAccuracy: false } }),
      "top-right",
    );
    m.on("load", () => {
      // The container may still be settling into its final size when the map is constructed.
      m.resize();
      m.fitBounds(PROVINCE, {
        padding: { top: 72, bottom: 72, left: 8, right: 8 },
        duration: 0,
      });
      // Compact attribution opens on load; start it closed so it does not cover the place card.
      m.getContainer()
        .querySelector(".maplibregl-ctrl-attrib")
        ?.classList.remove("maplibregl-compact-show");
      addLayers(m);
      ready = true;
    });
    map = m;
    return () => m.remove();
  });

  $effect(() => {
    if (!ready || !map) return;
    for (const [group, ids] of Object.entries(GROUPS)) {
      const visible = layers[group as keyof Layers] ? "visible" : "none";
      for (const id of ids) map.setLayoutProperty(id, "visibility", visible);
    }
  });

  $effect(() => {
    if (!ready || !map) return;
    const filter: FilterSpecification = [
      "in",
      ["get", "id"],
      ["literal", eventDesa],
    ];
    map.setFilter("desa-events", filter);
    map.setFilter("desa-events-line", filter);
  });

  $effect(() => {
    if (!ready || !map) return;
    map.setFilter("kec-bmkg", ["in", ["get", "id"], ["literal", bmkgKec]]);
  });

  $effect(() => {
    if (!ready || !map) return;
    map.setFilter("desa-selected", ["==", ["get", "id"], selected ?? ""]);
    const f =
      selected && desaGeo.features.find((f) => f.properties?.id === selected);
    if (!f) return;
    const b = new LngLatBounds();
    const walk = (c: unknown): void => {
      if (typeof (c as number[])[0] === "number")
        b.extend(c as [number, number]);
      else (c as unknown[]).forEach(walk);
    };
    walk((f.geometry as Polygon | MultiPolygon).coordinates);
    const wide = window.matchMedia("(min-width: 768px)").matches;
    map.fitBounds(b, {
      padding: wide
        ? { top: 80, bottom: 40, left: 440, right: 40 }
        : { top: 120, bottom: window.innerHeight * 0.55, left: 24, right: 24 },
      maxZoom: 14,
      duration: matchMedia("(prefers-reduced-motion: reduce)").matches
        ? 0
        : 900,
    });
  });
</script>

<!-- MapLibre's stylesheet sets the container to position: relative, so the positioning lives on a wrapper. -->
<div class="absolute inset-0">
  <div
    bind:this={container}
    class="h-full w-full"
    role="application"
    aria-label="Peta banjir Bangka Belitung"
  ></div>
</div>
