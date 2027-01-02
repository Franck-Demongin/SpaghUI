import { currentRender, uploadRenderAsset } from "../shared/render-source.js";
import { collectWorkflowImages } from "../shared/workflow-images.js";
import { iconSvg } from "../shared/icons.js";

export const replaceFields = true;

const ASSET_ID = /^[a-f0-9]{64}$/;
const RENDER_POLL_MS = 700;
const GALLERY_POLL_MS = 700;

function ensureGalleryStyle() {
  if (document.getElementById("nex-loader-gallery-style")) return;
  const style = document.createElement("style");
  style.id = "nex-loader-gallery-style";
  style.textContent = `
    .nex-gallery-backdrop { position:fixed; inset:0; z-index:9300; background:rgba(4,8,14,.72);
      display:flex; align-items:center; justify-content:center; padding:18px; }
    .nex-gallery-panel { width:min(820px,94vw); max-height:86vh; display:flex; flex-direction:column;
      background:#141c27; color:#e2e8f2; border:1px solid #3c4d63; border-radius:10px;
      box-shadow:0 18px 48px rgba(0,0,0,.5); overflow:hidden; outline:none; }
    .nex-gallery-head { display:flex; align-items:center; gap:8px; padding:10px 12px;
      border-bottom:1px solid #2a3849; background:#192331; }
    .nex-gallery-head h2 { margin:0; font-size:14px; flex:1; }
    .nex-gallery-btn { padding:3px 8px; border:1px solid var(--line,#485970); border-radius:4px;
      background:#202b39; color:var(--text,#e2e8f2); cursor:pointer; font-size:12px; }
    .nex-gallery-btn:hover { border-color:var(--accent,#84efd5); }
    .nex-gallery-body { overflow:auto; padding:10px 12px 14px; display:grid; gap:8px; min-height:80px;
      align-content:start; }
    .nex-gallery-grid { display:flex; flex-wrap:wrap; gap:8px; align-content:flex-start;
      align-items:flex-start; justify-content:flex-start; }
    .nex-gallery-card { position:relative; flex:0 0 var(--nex-gallery-card-width,150px);
      width:var(--nex-gallery-card-width,150px); max-width:100%; min-width:0;
      display:grid; gap:4px; padding:5px; text-align:left; cursor:pointer;
      border:1px solid #2a3849; border-radius:7px; background:#192331; color:#e2e8f2; }
    .nex-gallery-card:hover:not(:disabled) { border-color:var(--accent,#84efd5); }
    .nex-gallery-card.current { border-color:var(--accent,#84efd5); box-shadow:0 0 0 1px var(--accent,#84efd5) inset; }
    .nex-gallery-card:disabled { cursor:default; opacity:.7; }
    .nex-gallery-thumb { position:relative; display:flex; align-items:center; justify-content:center;
      width:100%; aspect-ratio:4/3; background:#0f1620; border-radius:5px; overflow:hidden;
      color:#7f90a3; font-size:10px; text-align:center; padding:4px; }
    .nex-gallery-thumb img { display:block; width:100%; height:100%; object-fit:contain; }
    .nex-gallery-badge { position:absolute; right:3px; bottom:3px; padding:1px 4px; border-radius:4px;
      background:rgba(15,22,32,.85); color:#b9c7d6; font-size:9px; }
    .nex-gallery-kind { position:absolute; left:8px; top:8px; z-index:1; padding:1px 4px;
      border-radius:4px; background:rgba(15,22,32,.85); color:#b9c7d6; font-size:9px; }
    .nex-gallery-card[data-kind="input"] .nex-gallery-kind { color:#9ae5c5; }
    .nex-gallery-card[data-kind="preview"] .nex-gallery-kind { color:#b3c8f9; }
    .nex-gallery-name { font-size:11px; line-height:1.25; overflow:hidden; text-overflow:ellipsis;
      white-space:nowrap; }
    .nex-gallery-meta { font-size:9px; color:#7f90a3; overflow:hidden; text-overflow:ellipsis;
      white-space:nowrap; }
    .nex-gallery-empty { color:#7f90a3; font-size:11px; padding:4px 0 8px; }
    .nex-gallery-status { padding:4px 12px; font-size:11px; color:#93a4b8; background:#141c27;
      border-top:1px solid #2a3849; min-height:16px; }
    .nex-gallery-status.error { color:#fca5a5; }
  `;
  document.head.appendChild(style);
}

function iconButton(label, iconName, action, className) {
  const item = document.createElement("button");
  item.type = "button";
  item.className = `node-icon-button ${className}`;
  item.title = label;
  item.setAttribute("aria-label", label);
  item.appendChild(iconSvg(iconName));
  item.addEventListener("click", action);
  return item;
}

function basename(value) {
  return typeof value === "string" ? value.split(/[\\/]/).pop() : "";
}

export function render(panel, context) {
  let disposed = false;
  let busy = false;
  let renderTimer = null;
  let gallery = null;
  context.onDispose(() => {
    disposed = true;
    if (renderTimer) {
      clearInterval(renderTimer);
      renderTimer = null;
    }
    closeGallery();
  });
  const params = context.params ?? {};
  const source = typeof params.source === "string" ? params.source.trim() : "demo";
  const demo = source === "demo";
  const known = demo || ASSET_ID.test(source);

  const box = document.createElement("div");
  box.style.cssText = "display:grid;gap:6px;min-width:0;font-size:12px;color:var(--muted)";

  const preview = document.createElement("button");
  preview.type = "button";
  preview.className = "asset-preview";
  preview.title = "Click to choose an image file, or drop one here";
  preview.style.cssText = "display:flex;align-items:center;justify-content:center;min-height:70px;width:100%;padding:0;border:1px solid var(--line,#485970);border-radius:5px;background:#19212d;overflow:hidden;cursor:pointer";
  let previewImage = null;
  if (known) {
    const image = document.createElement("img");
    image.src = demo ? "/demo.png" : `/api/assets/${source}/preview`;
    image.alt = "Current image";
    image.style.cssText = "display:block;max-width:100%;max-height:170px;object-fit:contain;pointer-events:none";
    preview.append(image);
    previewImage = image;
  } else {
    const missing = document.createElement("span");
    missing.style.cssText = "padding:8px;text-align:center;overflow-wrap:anywhere;pointer-events:none";
    missing.textContent = "Drop an image or click to choose.";
    preview.append(missing);
  }

  const name = document.createElement("div");
  name.style.cssText = "color:var(--text,#e2e8f2);overflow-wrap:anywhere";
  name.textContent = demo ? "Sample image"
    : basename(params.label) || (known ? "Imported image" : "No image");
  if (known && !demo) name.title = source;

  const dimensions = document.createElement("div");
  dimensions.textContent = known ? "Measuring…" : "";

  const status = document.createElement("div");
  status.style.cssText = "font-size:11px;overflow-wrap:anywhere";

  const renderRow = document.createElement("div");
  renderRow.style.cssText = "display:flex;align-items:center;gap:6px;";
  const uploadButton = iconButton(
    "Choisir une image depuis le navigateur",
    "upload",
    () => { if (!busy && !disposed) fileInput.click(); },
    "nex-loader-upload",
  );
  const galleryButton = iconButton(
    "Voir la galerie d'images",
    "gallery",
    openGallery,
    "nex-loader-gallery",
  );
  const renderButton = iconButton(
    "Charger la preview active du workflow actif",
    "preview",
    importRender,
    "nex-loader-render",
  );
  renderRow.append(uploadButton, galleryButton, renderButton);

  const fileInput = document.createElement("input");
  fileInput.type = "file";
  fileInput.accept = "image/*";
  fileInput.hidden = true;
  fileInput.style.display = "none";

  box.append(preview, name, dimensions, renderRow, status, fileInput);
  panel.append(box);

  if (known) {
    const probe = new Image();
    const done = () => {
      if (disposed) return;
      if (!probe.naturalWidth || !probe.naturalHeight) {
        dimensions.textContent = "Dimensions unavailable.";
        return;
      }
      dimensions.textContent = `${probe.naturalWidth} × ${probe.naturalHeight} px`;
    };
    probe.addEventListener("load", done);
    probe.addEventListener("error", () => {
      if (!disposed) dimensions.textContent = "Dimensions unavailable.";
    });
    probe.src = demo ? "/demo.png" : `/api/assets/${source}/image`;
  }

  function highlight(active) {
    preview.style.borderColor = active ? "var(--accent,#84efd5)" : "var(--line,#485970)";
    preview.style.background = active ? "#223140" : "#19212d";
  }

  function updateRenderButton() {
    if (disposed) return;
    uploadButton.disabled = Boolean(busy);
    uploadButton.title = busy ? "Import en cours…" : "Choisir une image depuis le navigateur";
    uploadButton.setAttribute("aria-label", uploadButton.title);
    galleryButton.disabled = Boolean(busy);
    galleryButton.title = busy ? "Import en cours…" : "Voir la galerie d'images";
    galleryButton.setAttribute("aria-label", galleryButton.title);
    const render = currentRender(context);
    renderButton.disabled = Boolean(busy || !render);
    const title = busy
      ? "Import en cours…"
      : (!render ? "Aucune preview image disponible — lancez le workflow"
        : "Charger la preview active du workflow actif");
    renderButton.title = title;
    renderButton.setAttribute("aria-label", title);
  }

  async function importRender() {
    if (busy || disposed) return;
    const render = currentRender(context);
    if (!render) { updateRenderButton(); return; }
    busy = true;
    updateRenderButton();
    status.textContent = "Importing preview…";
    try {
      const data = await uploadRenderAsset(render);
      if (disposed) return;
      if (source === data.asset) {
        status.textContent = "Cette preview est déjà chargée.";
        return;
      }
      context.setParams({ source: data.asset, label: "preview.png" });
    } catch (error) {
      if (!disposed) status.textContent = error?.message || "Could not import the preview.";
    } finally {
      busy = false;
      if (!disposed) updateRenderButton();
    }
  }

  async function upload(file) {
    if (busy) return;
    busy = true;
    updateRenderButton();
    status.textContent = `Importing ${file.name}…`;
    try {
      const response = await request("/api/assets", {
        method: "POST", headers: { "Content-Type": "application/octet-stream" }, body: file,
      });
      const { asset } = await response.json();
      if (!asset) throw new Error("Import failed.");
      if (disposed) return;
      context.setParams({ source: asset, label: basename(file.name) });
    } catch (error) {
      if (!disposed) status.textContent = error?.message || "Could not import the image.";
    } finally {
      busy = false;
      if (!disposed) updateRenderButton();
    }
  }

  fileInput.addEventListener("change", () => {
    const file = fileInput.files?.[0];
    fileInput.value = "";
    if (!file || disposed) return;
    upload(file);
  });

  preview.addEventListener("click", () => {
    if (busy || disposed) return;
    fileInput.click();
  });

  preview.addEventListener("contextmenu", event => {
    // The sample image is not a user asset: keep the generic node menu there.
    if (!known || demo || !previewImage?.naturalWidth) return;
    const localId = context.nodeId.split("/").at(-1);
    const node = nodes.find(item => item.id === localId);
    if (!node) return;
    const url = demo ? "/demo.png" : `/api/assets/${source}/image`;
    openImageMenu(event, url, node);
    if (!nodeWeb.has("orion4d_maskpro")) return;
    const menu = document.querySelector(".image-menu");
    if (!menu) return;
    const linked = nodes.filter(candidate => {
      const input = connection(candidate.inputs.image);
      return candidate.type === "orion4d_maskpro" && input?.node === node.id && input.port === "out";
    });
    if (linked.length <= 1) {
      menu.append(button("Open in MaskPro", () => openMaskPro(node, linked[0])));
    } else {
      linked.forEach((candidate, index) => menu.append(button(
        `Open in MaskPro ${index + 1}${candidate.title ? " · " + candidate.title : ""}`,
        () => openMaskPro(node, candidate))));
    }
  });

  box.addEventListener("dragenter", event => {
    if (!event.dataTransfer?.types.includes("Files")) return;
    event.preventDefault();
    event.stopPropagation();
    highlight(true);
  });
  box.addEventListener("dragover", event => {
    if (!event.dataTransfer?.types.includes("Files")) return;
    event.preventDefault();
    event.stopPropagation();
    event.dataTransfer.dropEffect = "copy";
    highlight(true);
  });
  box.addEventListener("dragleave", event => {
    if (!event.dataTransfer?.types.includes("Files")) return;
    event.stopPropagation();
    if (!box.contains(event.relatedTarget)) highlight(false);
  });
  box.addEventListener("drop", event => {
    if (!event.dataTransfer?.types.includes("Files")) return;
    event.preventDefault();
    event.stopPropagation();
    highlight(false);
    if (busy) return;
    if (event.dataTransfer.files.length !== 1) {
      status.textContent = "Drop one image at a time.";
      return;
    }
    upload(event.dataTransfer.files[0]);
  });

  function currentGalleryTab() {
    try {
      if (typeof activeTab === "undefined" || !activeTab?.root) return null;
      if (context.cacheId && activeTab.root.cacheId && activeTab.root.cacheId !== context.cacheId) return null;
      return activeTab;
    } catch {
      return null;
    }
  }

  function galleryDefinitions() {
    try { return typeof definitions !== "undefined" && definitions ? definitions : {}; } catch { return {}; }
  }

  function collectGallery(timestamp) {
    const tab = currentGalleryTab();
    if (!tab?.root) return { inputs: [], previews: [] };
    return collectWorkflowImages(tab.root, galleryDefinitions(), {
      cacheId: context.cacheId || tab.root.cacheId,
      timestamp,
    });
  }

  function gallerySignature() {
    const tab = currentGalleryTab();
    if (!tab?.root) return "";
    const inv = collectGallery(null);
    const previewState = [];
    if (tab.previews) {
      for (const [id, preview] of tab.previews) {
        previewState.push([id, preview?.url || "", preview?.size || "",
          preview?.batch?.revision || "", preview?.batch?.length || 0, preview?.cached === true]);
      }
    }
    return JSON.stringify([
      tab.root.cacheId || "",
      inv.inputs.map(entry => [entry.asset, entry.label, entry.origins.length]),
      inv.previews.map(entry => [entry.nodeId, entry.name]),
      previewState,
    ]);
  }

  function setGalleryStatus(text, error = false) {
    if (!gallery) return;
    gallery.status.textContent = text || "";
    gallery.status.classList.toggle("error", Boolean(error));
  }

  function releaseGalleryThumbs() {
    if (!gallery) return;
    for (const url of gallery.thumbUrls) URL.revokeObjectURL(url);
    gallery.thumbUrls = [];
  }

  function layoutGalleryGrids() {
    if (!gallery) return;
    const gap = 8;
    const target = 150;
    const min = 115;
    const max = 190;
    const grid = gallery.grid;
    const width = grid.clientWidth;
    if (!width) return;
    const bodyWidth = gallery.body.clientWidth;
    gallery.lastBodyWidth = bodyWidth;
    const maxColumns = Math.max(1, Math.floor((width + gap) / (min + gap)));
    const targetColumns = Math.max(1, Math.round((width + gap) / (target + gap)));
    const minColumns = Math.max(1, Math.ceil((width + gap) / (max + gap)));
    let columns = Math.min(maxColumns, Math.max(minColumns, targetColumns));
    let cardWidth = Math.floor((width - (columns - 1) * gap) / columns);
    if (cardWidth < min && columns > 1) {
      columns -= 1;
      cardWidth = Math.floor((width - (columns - 1) * gap) / columns);
    }
    grid.style.setProperty("--nex-gallery-card-width", `${cardWidth}px`);
    const card = grid.querySelector(".nex-gallery-card");
    if (!card) {
      gallery.body.style.minHeight = "";
      gallery.body.style.maxHeight = "";
      return;
    }
    const bodyStyle = getComputedStyle(gallery.body);
    const padding = (parseFloat(bodyStyle.paddingTop) || 0) + (parseFloat(bodyStyle.paddingBottom) || 0);
    const cardHeight = card.getBoundingClientRect().height;
    if (!(cardHeight > 0)) return;
    const minRows = 2;
    const maxRows = 3;
    gallery.body.style.minHeight = `${Math.ceil(minRows * cardHeight + (minRows - 1) * gap + padding)}px`;
    gallery.body.style.maxHeight = `${Math.ceil(maxRows * cardHeight + (maxRows - 1) * gap + padding)}px`;
  }

  function closeGallery() {
    if (!gallery) return;
    clearInterval(gallery.timer);
    gallery.observer?.disconnect();
    if (gallery.onResize) window.removeEventListener("resize", gallery.onResize);
    if (gallery.onKey) document.removeEventListener("keydown", gallery.onKey, true);
    releaseGalleryThumbs();
    gallery.backdrop.remove();
    gallery = null;
  }

  function currentSourceValue() {
    try {
      const current = context.getParams?.();
      if (current && typeof current.source === "string") return current.source.trim();
    } catch {}
    return source;
  }

  function selectInput(entry) {
    context.setParams({ source: entry.demo ? "demo" : entry.asset, label: entry.label || "" });
    closeGallery();
  }

  async function selectPreview(entry, card) {
    if (!gallery || gallery.busy) return;
    gallery.busy = true;
    card.disabled = true;
    setGalleryStatus(`Import du rendu « ${entry.name} »…`);
    try {
      const data = await uploadRenderAsset(entry.imageUrl);
      if (disposed || !gallery) return;
      if (!data.asset) throw new Error("Import du rendu impossible.");
      context.setParams({ source: data.asset, label: entry.label });
      closeGallery();
    } catch (error) {
      if (gallery) setGalleryStatus(error?.message || "Import du rendu impossible.", true);
    } finally {
      if (gallery) {
        gallery.busy = false;
        card.disabled = false;
      }
    }
  }

  function galleryCard(entry, generation) {
    const current = currentSourceValue();
    const card = document.createElement("button");
    card.type = "button";
    card.className = "nex-gallery-card";
    card.dataset.kind = entry.kind;
    if (entry.kind === "input") {
      card.dataset.asset = entry.demo ? "demo" : entry.asset;
      if (current === card.dataset.asset) card.classList.add("current");
    } else {
      card.dataset.preview = entry.nodeId;
    }
    const kind = document.createElement("span");
    kind.className = "nex-gallery-kind";
    kind.textContent = entry.kind === "input" ? "Entrée" : "Rendu";
    const thumb = document.createElement("span");
    thumb.className = "nex-gallery-thumb";
    thumb.textContent = entry.kind === "preview" ? "Chargement…" : "Chargement…";
    const name = document.createElement("span");
    name.className = "nex-gallery-name";
    name.textContent = entry.kind === "input" ? entry.label : entry.name;
    name.title = entry.kind === "input" ? entry.label : entry.name;
    const meta = document.createElement("span");
    meta.className = "nex-gallery-meta";
    if (entry.kind === "input") {
      const names = [...new Set(entry.origins.map(origin => origin.name).filter(Boolean))];
      meta.textContent = names.join(" · ") || "Image";
      meta.title = entry.asset;
    } else {
      meta.textContent = entry.nodeId;
      meta.title = entry.nodeId;
    }
    card.append(thumb, name, meta, kind);

    if (entry.kind === "input") {
      const image = document.createElement("img");
      image.alt = entry.label;
      image.loading = "lazy";
      image.decoding = "async";
      image.src = entry.thumbnailUrl;
      image.addEventListener("load", () => { if (thumb.isConnected) thumb.replaceChildren(image); });
      image.addEventListener("error", () => {
        if (!thumb.isConnected) return;
        thumb.textContent = "Image indisponible";
        card.disabled = true;
      });
      card.addEventListener("click", () => { if (!card.disabled) selectInput(entry); });
    } else {
      const badge = document.createElement("span");
      badge.className = "nex-gallery-badge";
      badge.hidden = true;
      thumb.append(badge);
      card.addEventListener("click", () => {
        if (!card.disabled) selectPreview(entry, card);
      });
      (async () => {
        try {
          const response = await fetch(entry.thumbnailUrl, { cache: "no-store" });
          if (!response.ok) throw new Error(`HTTP ${response.status}`);
          const blob = await response.blob();
          if (!blob.size) throw new Error("Rendu vide.");
          if (generation !== gallery?.generation || !gallery) return;
          const url = URL.createObjectURL(blob);
          gallery.thumbUrls.push(url);
          const image = document.createElement("img");
          image.alt = entry.name;
          image.src = url;
          const count = Number(response.headers.get("X-Series-Length") || 0);
          if (Number.isFinite(count) && count > 1) {
            badge.textContent = `${count} images`;
            badge.hidden = false;
          }
          thumb.replaceChildren(image, badge);
        } catch {
          if (generation !== gallery?.generation || !gallery) return;
          thumb.textContent = "Aucun rendu en cache";
          card.disabled = true;
          card.title = "Aucun rendu en cache — lancez le workflow";
        }
      })();
    }
    return card;
  }

  async function refreshGallery(cacheBust = false) {
    if (!gallery) return;
    const generation = ++gallery.generation;
    releaseGalleryThumbs();
    gallery.grid.replaceChildren();
    const tab = currentGalleryTab();
    const signature = gallerySignature();
    gallery.lastSignature = signature;
    if (!tab?.root) {
      const empty = document.createElement("p");
      empty.className = "nex-gallery-empty";
      empty.textContent = "Aucun workflow actif.";
      gallery.grid.append(empty);
      setGalleryStatus("");
      return;
    }
    const inventory = collectGallery(cacheBust ? Date.now() : null);
    setGalleryStatus("");
    const entries = [...inventory.inputs, ...inventory.previews];
    if (!entries.length) {
      const empty = document.createElement("p");
      empty.className = "nex-gallery-empty";
      empty.textContent = "Aucune image de Load Image, nexLoader ou nœud d'aperçu dans ce workflow.";
      gallery.grid.append(empty);
      return;
    }
    for (const entry of entries) gallery.grid.append(galleryCard(entry, generation));
    layoutGalleryGrids();
  }

  function openGallery() {
    if (disposed || busy) return;
    closeGallery();
    ensureGalleryStyle();
    const backdrop = document.createElement("div");
    backdrop.className = "nex-gallery-backdrop";
    const panel = document.createElement("div");
    panel.className = "nex-gallery-panel";
    panel.tabIndex = -1;
    panel.setAttribute("role", "dialog");
    panel.setAttribute("aria-modal", "true");
    panel.setAttribute("aria-label", "Galerie d'images");
    const head = document.createElement("div");
    head.className = "nex-gallery-head";
    const title = document.createElement("h2");
    title.textContent = "Galerie d'images";
    const refresh = document.createElement("button");
    refresh.type = "button";
    refresh.className = "nex-gallery-btn nex-gallery-refresh";
    refresh.textContent = "Rafraîchir";
    const close = document.createElement("button");
    close.type = "button";
    close.className = "nex-gallery-btn nex-gallery-close";
    close.textContent = "×";
    close.title = "Fermer la galerie";
    close.setAttribute("aria-label", "Fermer la galerie");
    head.append(title, refresh, close);
    const body = document.createElement("div");
    body.className = "nex-gallery-body";
    const grid = document.createElement("div");
    grid.className = "nex-gallery-grid";
    body.append(grid);
    const status = document.createElement("div");
    status.className = "nex-gallery-status";
    status.setAttribute("role", "status");
    panel.append(head, body, status);
    backdrop.append(panel);
    document.body.append(backdrop);

    gallery = {
      backdrop, panel, body, grid, status,
      generation: 0,
      timer: null,
      thumbUrls: [],
      busy: false,
      lastSignature: "",
      lastBodyWidth: 0,
      onKey: event => {
        if (event.key === "Escape") {
          event.preventDefault();
          event.stopPropagation();
          closeGallery();
        }
      },
    };
    for (const type of ["pointerdown", "mousedown", "wheel", "dblclick", "contextmenu", "keydown"]) {
      backdrop.addEventListener(type, event => event.stopPropagation());
    }
    backdrop.addEventListener("mousedown", event => { if (event.target === backdrop) closeGallery(); });
    close.addEventListener("click", closeGallery);
    refresh.addEventListener("click", () => refreshGallery(true));
    document.addEventListener("keydown", gallery.onKey, true);
    if (typeof ResizeObserver !== "undefined") {
      gallery.observer = new ResizeObserver(() => {
        if (!gallery) return;
        const width = gallery.body.clientWidth;
        if (width === gallery.lastBodyWidth) return;
        layoutGalleryGrids();
      });
      gallery.observer.observe(body);
    } else {
      gallery.onResize = () => layoutGalleryGrids();
      window.addEventListener("resize", gallery.onResize);
    }
    panel.focus();
    refreshGallery(false);
    gallery.timer = setInterval(() => {
      if (!gallery || gallery.busy) return;
      const tab = currentGalleryTab();
      if (!tab) { closeGallery(); return; }
      if (gallerySignature() !== gallery.lastSignature) refreshGallery(false);
    }, GALLERY_POLL_MS);
  }

  updateRenderButton();
  renderTimer = setInterval(() => {
    if (disposed) return;
    updateRenderButton();
  }, RENDER_POLL_MS);
}
