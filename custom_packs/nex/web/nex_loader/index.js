import { currentRender, uploadRenderAsset } from "../shared/render-source.js";

export const replaceFields = true;

const ASSET_ID = /^[a-f0-9]{64}$/;
const RENDER_POLL_MS = 700;

function basename(value) {
  return typeof value === "string" ? value.split(/[\\/]/).pop() : "";
}

export function render(panel, context) {
  let disposed = false;
  let busy = false;
  let renderTimer = null;
  context.onDispose(() => {
    disposed = true;
    if (renderTimer) {
      clearInterval(renderTimer);
      renderTimer = null;
    }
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
    "M12 16V3m-5 5 5-5 5 5M4 15v5h16v-5",
    () => { if (!busy && !disposed) fileInput.click(); },
    "nex-loader-upload",
  );
  const renderButton = iconButton(
    "Charger le dernier rendu image du workflow actif",
    "M3 8V5h18v14H3v-3m0-4h10m-4-4 4 4-4 4",
    importRender,
    "nex-loader-render",
  );
  uploadButton.textContent = "";
  renderButton.textContent = "";
  renderRow.append(uploadButton, renderButton);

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
    const render = currentRender(context);
    renderButton.disabled = Boolean(busy || !render);
    const title = busy
      ? "Import en cours…"
      : (!render ? "Aucun rendu image disponible — lancez le workflow"
        : "Charger le dernier rendu image du workflow actif");
    renderButton.title = title;
    renderButton.setAttribute("aria-label", title);
  }

  async function importRender() {
    if (busy || disposed) return;
    const render = currentRender(context);
    if (!render) { updateRenderButton(); return; }
    busy = true;
    updateRenderButton();
    status.textContent = "Importing render…";
    try {
      const data = await uploadRenderAsset(render);
      if (disposed) return;
      if (source === data.asset) {
        status.textContent = "Ce rendu est déjà chargé.";
        return;
      }
      context.setParams({ source: data.asset, label: "rendu.png" });
    } catch (error) {
      if (!disposed) status.textContent = error?.message || "Could not import the render.";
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

  updateRenderButton();
  renderTimer = setInterval(() => {
    if (disposed) return;
    updateRenderButton();
  }, RENDER_POLL_MS);
}
