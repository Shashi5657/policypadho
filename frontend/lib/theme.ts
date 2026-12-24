export type ThemeChoice = "light" | "dark" | "system";

/** Runs before the page is drawn, so a dark page never flashes white first. */
export const THEME_SCRIPT = `(() => {
  const dark = matchMedia("(prefers-color-scheme: dark)");
  const apply = () => {
    let choice = "system";
    try { choice = localStorage.getItem("theme") || "system"; } catch {}
    const isDark = choice === "dark" || (choice === "system" && dark.matches);
    document.documentElement.dataset.theme = isDark ? "dark" : "light";
    document.documentElement.dataset.themeChoice = choice; // places the circle in the switch
  };
  apply();
  dark.addEventListener("change", apply);
  addEventListener("theme-choice", apply);
  addEventListener("storage", apply);
})()`;

export function readTheme(): ThemeChoice {
  try {
    const saved = localStorage.getItem("theme");
    return saved === "light" || saved === "dark" ? saved : "system";
  } catch {
    return "system";
  }
}

export function saveTheme(choice: ThemeChoice) {
  const change = () => {
    try {
      localStorage.setItem("theme", choice);
    } catch {
      // Storage can be blocked. The choice is then simply not remembered.
    }
    window.dispatchEvent(new Event("theme-choice"));
  };
  if (document.startViewTransition) document.startViewTransition(change);
  else change();
}

export function onThemeChange(listener: () => void) {
  window.addEventListener("theme-choice", listener);
  window.addEventListener("storage", listener);
  return () => {
    window.removeEventListener("theme-choice", listener);
    window.removeEventListener("storage", listener);
  };
}
