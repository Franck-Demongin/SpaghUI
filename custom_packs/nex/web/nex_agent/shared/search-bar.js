// Shared search bar component (PRD-047): reusable search input with icon,
// overlay clear button, optional debounce and Escape/focus semantics.
import { iconSvg } from "../../shared/icons.js";

export function createSearchBar({
  placeholder = "Search…",
  ariaLabel = "Search",
  clearLabel = "Clear search",
  iconLabel = "Search",
  className = "",
  debounceMs = 0,
  onInput = null,
  onClear = null,
  onEscapeEmpty = null,
  onIconClick = null,
} = {}) {
  const root = document.createElement("div");
  root.className = ["nxa-search-bar", String(className || "").trim()].filter(Boolean).join(" ");
  const icon = document.createElement(onIconClick ? "button" : "span");
  icon.className = onIconClick ? "nxa-search-bar-icon nxa-search-bar-icon-button" : "nxa-search-bar-icon";
  if (onIconClick) {
    icon.type = "button";
    icon.title = iconLabel;
    icon.setAttribute("aria-label", iconLabel);
  } else {
    icon.setAttribute("aria-hidden", "true");
  }
  icon.appendChild(iconSvg("search"));
  const input = document.createElement("input");
  input.type = "text";
  input.className = "nxa-search-bar-input";
  input.placeholder = placeholder;
  input.setAttribute("aria-label", ariaLabel);
  input.autocomplete = "off";
  input.spellcheck = false;
  const clearButton = document.createElement("button");
  clearButton.type = "button";
  clearButton.className = "nxa-search-bar-clear";
  clearButton.textContent = "×";
  clearButton.title = clearLabel;
  clearButton.setAttribute("aria-label", clearLabel);
  clearButton.hidden = true;
  root.append(icon, input, clearButton);

  const delay = Math.max(0, Number(debounceMs) || 0);
  let timer = null;
  let disposed = false;

  function cancelTimer() {
    if (timer !== null) {
      clearTimeout(timer);
      timer = null;
    }
  }
  function syncClear() {
    clearButton.hidden = !input.value.trim();
  }
  function notifyInput() {
    if (disposed) return;
    syncClear();
    const value = input.value;
    cancelTimer();
    if (delay <= 0) {
      onInput?.(value);
      return;
    }
    timer = setTimeout(() => {
      timer = null;
      if (!disposed) onInput?.(value);
    }, delay);
  }
  function clear({ focus = true, emit = true } = {}) {
    cancelTimer();
    input.value = "";
    syncClear();
    if (emit) {
      if (onClear) onClear();
      else onInput?.("");
    }
    if (focus && input.isConnected && input.getClientRects().length) input.focus();
  }
  function setValue(value, { emit = false } = {}) {
    cancelTimer();
    input.value = String(value ?? "");
    syncClear();
    if (emit) {
      if (input.value) onInput?.(input.value);
      else if (onClear) onClear();
      else onInput?.("");
    }
  }
  const onInputEvent = () => notifyInput();
  const onClearClick = () => clear();
  const onIconClickHandler = event => {
    event.stopPropagation();
    onIconClick?.(event);
  };
  const onKeydown = event => {
    if (event.key !== "Escape") return;
    event.preventDefault();
    event.stopPropagation();
    if (input.value) clear();
    else if (onEscapeEmpty) onEscapeEmpty(event);
    else input.blur();
  };
  input.addEventListener("input", onInputEvent);
  input.addEventListener("keydown", onKeydown);
  clearButton.addEventListener("click", onClearClick);
  if (onIconClick) icon.addEventListener("click", onIconClickHandler);

  return {
    root,
    input,
    clear: clearButton,
    value: () => input.value,
    setValue,
    clear,
    syncClear,
    focus: () => input.focus(),
    dispose: () => {
      if (disposed) return;
      disposed = true;
      cancelTimer();
      input.removeEventListener("input", onInputEvent);
      input.removeEventListener("keydown", onKeydown);
      clearButton.removeEventListener("click", onClearClick);
      if (onIconClick) icon.removeEventListener("click", onIconClickHandler);
    },
  };
}
