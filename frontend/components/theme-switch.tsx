"use client";

import { useSyncExternalStore } from "react";
import { onThemeChange, readTheme, saveTheme, type ThemeChoice } from "@/lib/theme";

const CHOICES: { id: ThemeChoice; label: string; icon: React.ReactNode }[] = [
  {
    id: "light",
    label: "Light",
    icon: (
      <>
        <circle cx="10" cy="10" r="3.4" />
        <path d="M10 1.8v2.4M10 15.8v2.4M1.8 10h2.4M15.8 10h2.4M4.2 4.2l1.7 1.7M14.1 14.1l1.7 1.7M4.2 15.8l1.7-1.7M14.1 5.9l1.7-1.7" />
      </>
    ),
  },
  { id: "dark", label: "Dark", icon: <path d="M16.5 12A7 7 0 0 1 8 3.5a7 7 0 1 0 8.5 8.5Z" /> },
  {
    id: "system",
    label: "Same as my device",
    icon: <path d="M2.5 4h15v9.5h-15zM7 17h6M10 13.5V17" />,
  },
];

export function ThemeSwitch() {
  const choice = useSyncExternalStore(onThemeChange, readTheme, () => "system" as const);
  return (
    <div role="group" aria-label="Theme" className="relative flex flex-none rounded-full bg-ink/10 p-1">
      <span
        aria-hidden
        className="theme-circle absolute top-1 left-1 size-9 rounded-full bg-ground shadow-sm transition-transform duration-300"
      />
      {CHOICES.map((c) => (
        <button
          key={c.id}
          aria-label={c.label}
          title={c.label}
          aria-pressed={choice === c.id}
          onClick={() => saveTheme(c.id)}
          className="relative grid size-9 place-items-center rounded-full"
        >
          <svg viewBox="0 0 20 20" className="relative size-[18px]" fill="none" stroke="currentColor" strokeWidth="1.8" aria-hidden>
            {c.icon}
          </svg>
        </button>
      ))}
    </div>
  );
}
