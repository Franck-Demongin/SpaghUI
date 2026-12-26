export const replaceFields = true;

const ASSET_ID = /^[a-f0-9]{64}$/;

function basename(value) {
  return typeof value === "string" ? value.split(/[\\/]/).pop() : "";
}

export function render(panel, context) {
  let disposed = false;
  let busy = false;
  context.onDispose(() => { disposed = true; });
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

  box.append(preview, name, dimensions, status);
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

  async function upload(file) {
    if (busy) return;
    busy = true;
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
    }
  }

  async function pick() {
    if (busy) return;
    busy = true;
    preview.disabled = true;
    status.textContent = "Waiting for the file dialog…";
    try {
      const response = await request("/api/assets/pick", { method: "POST" });
      const { asset, label } = await response.json();
      if (!asset) {
        status.textContent = "No image selected.";
        return;
      }
      if (disposed) return;
      context.setParams({ source: asset, label: basename(label) });
    } catch (error) {
      if (!disposed) status.textContent = error?.message || "Could not open the image picker.";
    } finally {
      busy = false;
      if (!disposed) preview.disabled = false;
    }
  }

  preview.addEventListener("click", pick);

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
}
