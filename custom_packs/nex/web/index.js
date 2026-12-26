export const replaceFields = true;

const ASSET_ID = /^[a-f0-9]{64}$/;

function basename(value) {
  return typeof value === "string" ? value.split(/[\\/]/).pop() : "";
}

export function render(panel, context) {
  let disposed = false;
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
  preview.title = "Click to choose an image file";
  preview.style.cssText = "display:flex;align-items:center;justify-content:center;min-height:70px;width:100%;padding:0;border:1px solid var(--line,#485970);border-radius:5px;background:#19212d;overflow:hidden;cursor:pointer";
  if (known) {
    const image = document.createElement("img");
    image.src = demo ? "/demo.png" : `/api/assets/${source}/preview`;
    image.alt = "Current image";
    image.style.cssText = "display:block;max-width:100%;max-height:170px;object-fit:contain;pointer-events:none";
    preview.append(image);
  } else {
    const missing = document.createElement("span");
    missing.style.cssText = "padding:8px;text-align:center;overflow-wrap:anywhere;pointer-events:none";
    missing.textContent = "Unknown image source.";
    preview.append(missing);
  }

  const name = document.createElement("div");
  name.style.cssText = "color:var(--text,#e2e8f2);overflow-wrap:anywhere";
  name.textContent = demo ? "Sample image"
    : basename(params.label) || (known ? "Imported image" : "No image");
  if (known && !demo) name.title = source;

  const dimensions = document.createElement("div");
  dimensions.textContent = known ? "Measuring…" : "";

  const actions = document.createElement("div");
  actions.style.cssText = "display:flex;gap:6px;align-items:center";
  const browse = document.createElement("button");
  browse.type = "button";
  browse.className = "asset-browse browser-image-picker";
  browse.textContent = "Browse…";
  browse.title = "Choose an image file with the native dialog";
  const status = document.createElement("span");
  status.style.cssText = "font-size:11px;overflow-wrap:anywhere";
  actions.append(browse, status);

  box.append(preview, name, dimensions, actions);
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

  async function pick() {
    if (browse.disabled) return;
    browse.disabled = true;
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
      if (!disposed) {
        browse.disabled = false;
        preview.disabled = false;
      }
    }
  }

  browse.addEventListener("click", pick);
  preview.addEventListener("click", pick);
}
