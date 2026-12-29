// Panneau web minimal vanilla ES module (pas de build, pas de Lit).
export function render(panel, context) {
  const box = document.createElement("div");
  box.style.cssText = "padding:4px 0;font-size:12px;color:var(--muted,#93a4b8)";
  const params = context.getParams?.() || {};
  box.textContent = `Sandbox Example — valeur : ${params.value ?? "ok"}`;
  panel.append(box);
}
