// Panneau web minimal vanilla ES module (pas de build, pas de Lit).
export function render(panel, context) {
  const box = document.createElement("div");
  box.style.cssText = "padding:var(--nex-space-4) 0;font-size:var(--nex-font-size-12);color:var(--nex-color-text-muted)";
  const params = context.getParams?.() || {};
  box.textContent = `Sandbox Example — valeur : ${params.value ?? "ok"}`;
  panel.append(box);
}
