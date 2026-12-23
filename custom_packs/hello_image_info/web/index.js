export const replaceFields = true;

function line(label, value) {
  const row = document.createElement("div");
  row.style.cssText = "display:flex;justify-content:space-between;gap:10px;min-width:0";
  const name = document.createElement("span");
  name.textContent = label;
  const content = document.createElement("span");
  content.textContent = value;
  content.style.cssText = "min-width:0;text-align:right;color:var(--text,#e2e8f2);overflow-wrap:anywhere";
  row.append(name, content);
  return row;
}

export function render(panel, context) {
  let disposed = false;
  context.onDispose(() => { disposed = true; });
  const box = document.createElement("div");
  box.style.cssText = "display:grid;gap:6px;min-width:0;font-size:12px;color:var(--muted)";
  const summary = document.createElement("div");
  summary.style.cssText = "display:grid;gap:2px;min-width:0";
  const output = document.createElement("pre");
  output.style.cssText = "margin:0;padding:8px;max-height:180px;overflow:auto;border:1px solid var(--line,#485970);border-radius:5px;background:#19212d;color:#dbe6f5;font-size:11px;line-height:1.4;white-space:pre-wrap;overflow-wrap:anywhere";
  output.hidden = true;
  const status = document.createElement("div");
  status.style.cssText = "font-size:11px;color:var(--muted);overflow-wrap:anywhere";
  status.textContent = "Run the workflow to compute image info.";
  box.append(summary, output, status);
  panel.append(box);

  async function refresh() {
    try {
      const { ui } = await context.getEditorState();
      if (disposed) return;
      const info = ui?.image_info;
      if (!info) return;
      const alpha = info.has_alpha && info.alpha
        ? `${info.alpha.min}–${info.alpha.max}` : "none";
      const icc = info.icc_profile
        ? `${info.icc_profile.bytes} B · ${info.icc_profile.sha256.slice(0, 12)}…` : "none";
      const metadata = info.metadata_error
        ? "invalid JSON"
        : info.metadata == null ? "none" : "parsed";
      const rows = [
        ["Size", `${info.width} × ${info.height} px`],
        ["Pixels", `${info.pixels} · ${info.megapixels} MP · ${info.aspect_ratio}`],
        ["Mode / bands", `${info.mode} · ${info.bands} (${info.channels.join("/")})`],
        ["Alpha", alpha],
        ["ICC profile", icc],
        ["Metadata", `${metadata}${info.metadata_error ? " · " + info.metadata_error : ""}`],
        ["Image info keys", Object.keys(info.image_info ?? {}).join(", ") || "none"],
      ];
      summary.replaceChildren(...rows.map(([label, value]) => line(label, value)));
      output.textContent = JSON.stringify(info, null, 2);
      output.hidden = false;
      status.textContent = "Updated from the last run.";
    } catch (error) {
      if (!disposed) status.textContent = error?.message || "Run the workflow to compute image info.";
    }
  }
  refresh();
}
