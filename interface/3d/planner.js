"use strict";

const $ = (id) => document.getElementById(id);
const empty = () => ({ type: "FeatureCollection", features: [] });
const dataPath = (name) => "data/" + name;
const state = {
  plan: "shade_first",
  width: "median",
  overlay: "shade",
  siteId: null,
};
const motion = () =>
  matchMedia("(prefers-reduced-motion: reduce)").matches ? 0 : 550;
let scene,
  map,
  ready = false,
  focusMarker;
const trialTrees = new Map();
const sketchMode = () => state.plan === "sketch";
const shades = ["#d0e8e3", "#72c8c0", "#24a298", "#006f65"];
const heat = ["#ffeda9", "#ffba5d", "#f97641", "#b93541"];
const air = ["#fff2bc", "#eab770", "#d87a58", "#98394e"];

function layerLegend() {
  const x = state.overlay;
  const siteShade = x === "shade" && !!scene.plans[state.plan];
  const config = {
    shade: siteShade
      ? [
          "Added shade per sidewalk",
          "Four-hour mean · 23 June 2024",
          shades,
          ["0", ">0–5", ">5–20", ">20 m²"],
        ]
      : sketchMode()
        ? [
            "Custom layout",
            "Trial trees have no simulated shade result",
            [],
            [],
          ]
        : [
            "Existing landscape",
            "Baseline for the planting comparisons",
            [],
            [],
          ],
    heat: [
      "Mean radiant temperature",
      "Modeled sidewalks · 24 June 2025",
      heat,
      ["<50", "50–<60", "60–<70", "≥70 °C"],
    ],
    no2: [
      "Annual nitrogen dioxide",
      "Modeled road segments · July 2022–June 2023",
      air,
      ["<10", "10–<14", "14–<18", "≥18 ppb"],
    ],
    pm25: [
      "Annual fine particles",
      "Modeled road segments · July 2022–June 2023",
      air,
      ["<6", "6–<7", "7–<8", "≥8 µg/m³"],
    ],
    aerial: ["Aerial imagery", "USDA NAIP · 2022–23 mosaic", [], []],
  }[x];
  $("legendTitle").textContent = config[0];
  $("legendText").textContent = config[1];
  $("swatches").replaceChildren(
    ...config[3].map((label, i) => {
      const span = document.createElement("span"),
        swatch = document.createElement("i");
      swatch.style.background = config[2][i];
      span.append(swatch, label);
      return span;
    }),
  );
  document.querySelector(".dot.proposed").parentElement.hidden =
    state.plan === "baseline";
}

function detail(title, subtitle, rows = [], note = "") {
  const el = $("inspection"),
    heading = document.createElement("h2"),
    sub = document.createElement("p");
  heading.textContent = title;
  sub.textContent = subtitle;
  el.replaceChildren(heading, sub);
  if (rows.length) {
    const dl = document.createElement("dl");
    for (const [label, value] of rows) {
      const row = document.createElement("div"),
        a = document.createElement("dt"),
        b = document.createElement("dd");
      a.textContent = label;
      b.textContent = value;
      row.append(a, b);
      dl.append(row);
    }
    el.append(dl);
  }
  if (note) {
    const p = document.createElement("p");
    p.textContent = note;
    el.append(p);
  }
}

function defaultDetail() {
  detail(
    "Site details",
    "Select a tree, building or mapped sidewalk on the map.",
  );
}
function currentSites() {
  return sketchMode()
    ? scene.sketchSites
    : scene.plans[state.plan]?.sites || [];
}
function removeFocus() {
  if (focusMarker) focusMarker.remove();
  focusMarker = null;
}
function clearSelection() {
  state.siteId = null;
  $("site").value = "";
  removeFocus();
  refreshTrialButtons();
  if (sketchMode())
    detail(
      "Select a planting site",
      "Click an outlined point or choose an address. Trial dimensions apply to this layout only.",
    );
  else defaultDetail();
}
function refreshTrialButtons() {
  $("applyTree").disabled = !state.siteId;
  $("applyTree").textContent = trialTrees.has(state.siteId)
    ? "Update tree"
    : "Place tree";
  $("removeTree").disabled = !trialTrees.has(state.siteId);
  $("download").disabled = !trialTrees.size;
}
function inspectTrial(site) {
  const trial = trialTrees.get(site.id);
  if (trial) {
    $("trialHeight").value = trial.height;
    $("trialWidth").value = trial.width;
  }
  detail(
    site.address,
    "Inventory site " + site.id.slice(0, 8),
    trial
      ? [
          ["Trial tree height", trial.height + " m"],
          ["Trial crown width", trial.width + " m"],
        ]
      : [],
    "Provisional planting space. Pit dimensions, utilities and access require local verification.",
  );
  refreshTrialButtons();
}

function inspectSite(site, fly = false) {
  state.siteId = site.id;
  $("site").value = site.id;
  if (sketchMode()) {
    inspectTrial(site);
  } else {
    const width = site[state.width],
      original = site.original;
    const source =
      state.width === "median" && width !== original
        ? "Bronx canopy estimate, capped"
        : site.evidence;
    const rows = [
      ["Height · design", site.height + " m"],
      ["Crown diameter", Number(width.toFixed(2)) + " m"],
      ["Crown width source", source],
      ["Expanded soil", site.soil ? "Yes" : "No"],
    ];
    if (site.heat != null)
      rows.push(["Baseline radiant heat¹", site.heat.toFixed(1) + " °C"]);
    if (site.no2 != null)
      rows.push(["Annual NO₂²", site.no2.toFixed(1) + " ppb"]);
    if (site.pm25 != null)
      rows.push(["Annual PM₂.₅²", site.pm25.toFixed(1) + " µg/m³"]);
    detail(
      "#" + site.rank + " · " + site.address,
      site.species,
      rows,
      "¹ Nearby sidewalk, 24 June 2025. ² Nearest modeled road segment, 2022–23. Verify: " +
        (site.checks.join(", ") || "site access") +
        ".",
    );
  }
  if (!ready) return;
  removeFocus();
  const pin = document.createElement("div");
  pin.className = "focus-pin";
  focusMarker = new maplibregl.Marker({ element: pin })
    .setLngLat(site.xy)
    .addTo(map);
  if (fly) map.easeTo({ center: site.xy, zoom: 18.3, duration: motion() });
}

// Approximate the published crown envelope with three stepped cylinders.
// Use ellipsoidal metres per degree at the site's latitude for these metre-scale rings.
function disc(xy, radius) {
  const lat = (xy[1] * Math.PI) / 180;
  const north =
    111132.92 - 559.82 * Math.cos(2 * lat) + 1.175 * Math.cos(4 * lat);
  const east = 111412.84 * Math.cos(lat) - 93.5 * Math.cos(3 * lat);
  const ring = [];
  for (let i = 0; i < 24; i++) {
    const angle = (i * 2 * Math.PI) / 24;
    ring.push([
      xy[0] + (radius * Math.cos(angle)) / east,
      xy[1] + (radius * Math.sin(angle)) / north,
    ]);
  }
  return { type: "Polygon", coordinates: [[...ring, ring[0]]] };
}
function treeGeometry() {
  const data = empty(),
    points = empty();
  const trees = sketchMode() ? [...trialTrees.values()] : currentSites();
  for (const s of trees) {
    const width = sketchMode() ? s.width : s[state.width],
      h = s.height;
    const bands = [
      [0.19, 0, 0.45 * h, "#7f6346"],
      [width / 2, 0.45 * h, 0.8 * h, "#badf5e"],
      [width * 0.4, 0.8 * h, 0.91 * h, "#cbe871"],
      [width * 0.25, 0.91 * h, h, "#d8f177"],
    ];
    for (const [r, base, top, color] of bands)
      data.features.push({
        type: "Feature",
        geometry: disc(s.xy, r),
        properties: { site: s.id, base, top, color },
      });
    points.features.push({
      type: "Feature",
      geometry: { type: "Point", coordinates: s.xy },
      properties: { site: s.id },
    });
  }
  return { data, points };
}
function visibility(id, show) {
  map.setLayoutProperty(id, "visibility", show ? "visible" : "none");
}
function render() {
  if (!scene) return;
  const baseline = state.plan === "baseline",
    plan = scene.plans[state.plan];
  const sketch = sketchMode();
  $("widthSetting").hidden = sketch;
  $("sketchControls").hidden = !sketch;
  document.querySelector(".result-top span").textContent = sketch
    ? "Trees in your layout"
    : "Added sidewalk shade";
  document.querySelector('label[for="site"]').textContent = sketch
    ? "Choose a planting site"
    : "Inspect a proposed tree";
  $("width").disabled = baseline;
  $("site").disabled = baseline;
  $("shade").textContent = sketch
    ? String(trialTrees.size)
    : (baseline ? "0" : plan.totals[state.width].toFixed(1)) + " m²";
  $("resultNote").textContent = sketch
    ? "Exploratory layout · shade has not been simulated"
    : baseline
      ? "Reference landscape · no proposed trees"
      : "20 trees · 5 expanded pits · mean of four hours";
  const select = $("site");
  select.replaceChildren(
    new Option(
      baseline ? "No proposed trees" : "Choose by rank or address",
      "",
    ),
  );
  for (const s of currentSites())
    select.add(
      new Option(
        sketch
          ? s.address + " · " + s.id.slice(0, 6)
          : "#" + s.rank + " · " + s.address,
        s.id,
      ),
    );
  const selected = currentSites().find((s) => s.id === state.siteId);
  if (selected) inspectSite(selected);
  else clearSelection();
  layerLegend();
  if (!ready) return;
  const geometry = treeGeometry();
  map.getSource("trees").setData(geometry.data);
  map.getSource("locations").setData(geometry.points);
  visibility("sketch-sites", sketch);
  if (plan) {
    const val = ["get", state.plan + "_" + state.width + "_m2"];
    map.setPaintProperty("sidewalks", "fill-color", [
      "case",
      [">", val, 20],
      shades[3],
      [">", val, 5],
      shades[2],
      [">", val, 0],
      shades[1],
      shades[0],
    ]);
    map.setPaintProperty("sidewalks", "fill-opacity", [
      "case",
      [">", val, 0],
      0.9,
      0.31,
    ]);
  }
  visibility("sidewalks", state.overlay === "shade" && !!plan);
  for (const id of ["heat", "no2", "pm25"])
    visibility(id, id === state.overlay);
}

function overview(animate = true) {
  if (!ready) return;
  const bounds = new maplibregl.LngLatBounds();
  for (const xy of scene.boundary.features[0].geometry.coordinates[0])
    bounds.extend(xy);
  const pitched = $("tilt").getAttribute("aria-pressed") === "true";
  map.fitBounds(bounds, {
    padding: window.innerWidth < 760 ? 22 : 47,
    bearing: pitched ? -20 : 0,
    pitch: pitched ? 48 : 0,
    duration: animate ? motion() : 0,
  });
}

function pick(event) {
  const pt = event.point;
  const trees = map.queryRenderedFeatures(
    [
      [pt.x - 5, pt.y - 5],
      [pt.x + 5, pt.y + 5],
    ],
    { layers: ["tree-volume", "site-markers"] },
  );
  if (trees.length) {
    const s = currentSites().find((s) => s.id === trees[0].properties.site);
    if (s) {
      inspectSite(s);
      return;
    }
  }
  if (sketchMode()) {
    const candidates = map.queryRenderedFeatures(
      [
        [pt.x - 6, pt.y - 6],
        [pt.x + 6, pt.y + 6],
      ],
      { layers: ["sketch-sites"] },
    );
    if (candidates.length) {
      const site = scene.sketchSites.find(
        (s) => s.id === candidates[0].properties.site,
      );
      if (site) {
        inspectSite(site);
        return;
      }
    }
  }
  const f = map.queryRenderedFeatures(pt, {
    layers: [
      "buildings",
      "footprints",
      "existing-canopy",
      "sidewalks",
      "no2",
      "pm25",
    ],
  })[0];
  clearSelection();
  if (!f) return;
  const id = f.layer.id,
    p = f.properties;
  if (id === "buildings" || id === "footprints") {
    detail(
      "Building footprint",
      "NYC Open Data",
      [
        [
          "Estimated roof height",
          p.height != null ? p.height + " m" : "Unavailable",
        ],
      ],
      "Median LiDAR surface height above terrain within the footprint. Flat roof representation.",
    );
    return;
  }
  if (id === "existing-canopy") {
    detail(
      "Existing canopy patch",
      "Historical canopy-height model",
      [["Median height", p.height + " m"]],
      "Patch extent and height are generalized for display.",
    );
    return;
  }
  if (id === "sidewalks") {
    const value = p[state.plan + "_" + state.width + "_m2"];
    detail(
      "Sidewalk shade",
      "Sidewalk " + p.source_id,
      [["Mean added shade", value.toFixed(2) + " m²"]],
      "Mean across 13:00, 14:00, 15:00 and 16:00 EDT on 23 June 2024. The colour applies to the whole polygon.",
    );
    return;
  }
  const no2 = id === "no2";
  detail(
    no2 ? "Nitrogen dioxide" : "Fine particles",
    "Road segment " + p.segment_id,
    [
      [
        "Modeled annual mean",
        no2
          ? p.no2_ppb.toFixed(2) + " ppb"
          : p.pm25_ug_m3.toFixed(2) + " µg/m³",
      ],
      ["Monitoring passes", p.passes],
    ],
    "NYS DEC · July 2022–June 2023. The same historical layer is shown for every planting plan.",
  );
}

function initMap() {
  const coords = scene.aerial;
  map = new maplibregl.Map({
    container: "map",
    attributionControl: false,
    renderWorldCopies: false,
    center: [-73.9263, 40.81165],
    zoom: 16.8,
    pitch: 52,
    bearing: -22,
    minZoom: 15.5,
    maxZoom: 20.3,
    maxPitch: 70,
    maxBounds: [
      [coords[3][0], coords[3][1]],
      [coords[1][0], coords[1][1]],
    ],
    style: {
      version: 8,
      light: { anchor: "map", position: [1.4, 195, 42], intensity: 0.36 },
      sources: {},
      layers: [
        {
          id: "ground",
          type: "background",
          paint: { "background-color": "#d4daca" },
        },
      ],
    },
  });
  map.addControl(
    new maplibregl.NavigationControl({ visualizePitch: true }),
    "top-right",
  );
  map.addControl(
    new maplibregl.ScaleControl({ unit: "metric" }),
    "bottom-right",
  );
  map.on("error", (event) => {
    console.error(event.error);
    $("status").hidden = false;
    $("status").textContent =
      "A map layer could not load. Reload to try again.";
  });
  map.on("load", () => {
    function geo(id, url) {
      map.addSource(id, {
        type: "geojson",
        data: url,
        maxzoom: 20,
        tolerance: 0.15,
      });
    }
    function add(id, type, source, paint, extra = {}) {
      map.addLayer({ id, type, source, paint, ...extra });
    }
    map.addSource("aerial", {
      type: "image",
      url: dataPath("mott-haven.webp"),
      coordinates: coords,
    });
    add("aerial", "raster", "aerial", {
      "raster-saturation": -0.64,
      "raster-contrast": -0.18,
      "raster-brightness-min": 0.14,
      "raster-opacity": 0.88,
    });
    geo("core", scene.boundary);
    geo("roads-no2", dataPath("no2.geojson"));
    geo("roads-pm25", dataPath("pm25.geojson"));
    geo("walks", dataPath("sidewalks.geojson"));
    geo("roofs", dataPath("buildings.geojson"));
    geo("canopy", dataPath("canopy.geojson"));
    geo("trees", empty());
    geo("locations", empty());
    add("sidewalks", "fill", "walks", { "fill-color": shades[0] });
    map.addSource("temperature", {
      type: "image",
      url: dataPath("sidewalk-heat.png"),
      coordinates: scene.heatImage,
    });
    add("heat", "raster", "temperature", {
      "raster-resampling": "nearest",
      "raster-opacity": 0.92,
    });
    for (const [id, field, cuts] of [
      ["no2", "no2_ppb", [10, 14, 18]],
      ["pm25", "pm25_ug_m3", [6, 7, 8]],
    ]) {
      add(id, "line", "roads-" + id, {
        "line-color": [
          "step",
          ["get", field],
          air[0],
          cuts[0],
          air[1],
          cuts[1],
          air[2],
          cuts[2],
          air[3],
        ],
        "line-width": ["interpolate", ["linear"], ["zoom"], 15, 3, 18, 8],
      });
    }
    add("boundary", "line", "core", {
      "line-color": "#eef4db",
      "line-width": 1.5,
      "line-dasharray": [4, 3],
    });
    add("footprints", "fill", "roofs", {
      "fill-color": "#c3c4b8",
      "fill-opacity": 0.62,
    });
    add(
      "buildings",
      "fill-extrusion",
      "roofs",
      {
        "fill-extrusion-color": "#e4ded0",
        "fill-extrusion-height": ["get", "height"],
      },
      { filter: ["!=", ["get", "height"], null] },
    );
    add("existing-canopy", "fill-extrusion", "canopy", {
      "fill-extrusion-color": "#589078",
      "fill-extrusion-base": ["*", 0.62, ["get", "height"]],
      "fill-extrusion-height": ["get", "height"],
    });
    add("tree-volume", "fill-extrusion", "trees", {
      "fill-extrusion-color": ["get", "color"],
      "fill-extrusion-base": ["get", "base"],
      "fill-extrusion-height": ["get", "top"],
    });
    add("site-markers", "circle", "locations", {
      "circle-radius": [
        "interpolate",
        ["linear"],
        ["zoom"],
        15,
        3,
        17.4,
        4,
        19,
        1.5,
      ],
      "circle-color": "#dbf67a",
      "circle-stroke-width": 1.3,
      "circle-stroke-color": "#294b32",
    });
    const candidates = empty();
    candidates.features = scene.sketchSites.map((s) => ({
      type: "Feature",
      geometry: { type: "Point", coordinates: s.xy },
      properties: { site: s.id },
    }));
    geo("candidates", candidates);
    add("sketch-sites", "circle", "candidates", {
      "circle-radius": 5,
      "circle-color": "#fffaf0",
      "circle-opacity": 0.55,
      "circle-stroke-color": "#34503f",
      "circle-stroke-width": 1.5,
    });
    // Use known inventory addresses as anchors for these street labels.
    for (const [address, label] of [
      ["339 Morris Avenue", "Morris Avenue"],
      ["2535 3 Avenue", "Third Avenue"],
      ["112 Lincoln Avenue", "Lincoln Avenue"],
      ["7 Bruckner Boulevard", "Bruckner Boulevard"],
    ]) {
      const site = scene.sketchSites.find((s) => s.address === address);
      if (!site) continue;
      const tag = document.createElement("span");
      tag.className = "street-label";
      tag.textContent = label;
      const marker = new maplibregl.Marker({ element: tag, offset: [0, 14] })
        .setLngLat(site.xy)
        .addTo(map);
      marker.getElement().style.pointerEvents = "none";
    }
    ready = true;
    render();
    $("status").hidden = true;
    map.on("click", pick);
    map.on("moveend", () => {
      $("tilt").setAttribute("aria-pressed", String(map.getPitch() > 5));
    });
  });
}

$("applyTree").onclick = () => {
  const site = currentSites().find((s) => s.id === state.siteId);
  if (
    !sketchMode() ||
    !site ||
    !$("trialHeight").reportValidity() ||
    !$("trialWidth").reportValidity()
  )
    return;
  trialTrees.set(site.id, {
    ...site,
    height: $("trialHeight").valueAsNumber,
    width: $("trialWidth").valueAsNumber,
  });
  render();
};
$("removeTree").onclick = () => {
  trialTrees.delete(state.siteId);
  render();
};
$("download").onclick = () => {
  const fc = empty();
  fc.features = [...trialTrees.values()].map((s) => ({
    type: "Feature",
    geometry: { type: "Point", coordinates: s.xy },
    properties: {
      ps_id: s.id,
      address: s.address,
      scenario: "user_sketch",
      height_m: s.height,
      crown_diameter_m: s.width,
      feasibility: "provisional",
      shade_result: "not simulated",
    },
  }));
  const link = document.createElement("a");
  const href = URL.createObjectURL(
    new Blob([JSON.stringify(fc, null, 2)], { type: "application/geo+json" }),
  );
  link.href = href;
  link.download = "mott-haven-trial-trees.geojson";
  link.click();
  setTimeout(() => URL.revokeObjectURL(href), 1000);
};

document.querySelectorAll("input[name=plan]").forEach((r) =>
  r.addEventListener("change", () => {
    state.plan = r.value;
    render();
  }),
);
$("width").onchange = (e) => {
  state.width = e.target.value;
  render();
};
$("overlay").onchange = (e) => {
  state.overlay = e.target.value;
  render();
};
$("site").onchange = (e) => {
  const s = currentSites().find((s) => s.id === e.target.value);
  if (s) inspectSite(s, true);
  else clearSelection();
};
$("reset").onclick = () => overview();
$("tilt").onclick = () => {
  if (!ready) return;
  const tilt = map.getPitch() < 5;
  $("tilt").setAttribute("aria-pressed", String(tilt));
  map.easeTo({
    pitch: tilt ? 52 : 0,
    bearing: tilt ? -22 : 0,
    duration: motion(),
  });
};

(async () => {
  try {
    const response = await fetch(dataPath("scene.json"));
    if (!response.ok) throw Error("Scene " + response.status);
    scene = await response.json();
    render();
  } catch (error) {
    $("status").textContent =
      "The study data could not load. Reload this page.";
    console.error(error);
    return;
  }
  try {
    initMap();
  } catch (error) {
    $("status").textContent =
      "3D rendering is unavailable in this browser. The scenario totals and site list are available below or alongside the map.";
    $("tilt").disabled = $("reset").disabled = $("overlay").disabled = true;
    console.error(error);
  }
})();
