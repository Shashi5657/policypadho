"use client";

import { useId, useState } from "react";

export function FileDrop({ onFile, disabled }: { onFile: (file: File) => void; disabled?: boolean }) {
  const id = useId();
  const [over, setOver] = useState(false);

  return (
    <label
      htmlFor={id}
      onDragOver={(e) => {
        e.preventDefault();
        setOver(true);
      }}
      onDragLeave={() => setOver(false)}
      onDrop={(e) => {
        e.preventDefault();
        setOver(false);
        const file = e.dataTransfer.files[0];
        if (file && !disabled) onFile(file);
      }}
      className={`flex min-h-60 cursor-pointer flex-col items-center justify-center gap-3 border-[3px] border-dashed border-ink px-6 py-10 text-center transition-colors focus-within:outline-3 focus-within:outline-offset-4 focus-within:outline-link ${
        over ? "bg-ground" : "bg-ground/40 hover:bg-ground/80"
      }`}
    >
      <svg
        viewBox="0 0 48 56"
        aria-hidden
        className={`h-16 transition-transform duration-300 ${over ? "-translate-y-2" : ""}`}
      >
        <path d="M4 2h28l12 12v40H4z" className="fill-ground" stroke="currentColor" strokeWidth="3" />
        <path d="M32 2v12h12" fill="none" stroke="currentColor" strokeWidth="3" />
        <path d="M24 46V24m-8 8 8-8 8 8" fill="none" stroke="currentColor" strokeWidth="4" />
      </svg>
      <span className="text-xl font-bold">Drop your policy PDF here</span>
      <span className="text-base">or click to choose a file, up to 10 MB</span>
      <input
        id={id}
        type="file"
        accept="application/pdf,.pdf"
        disabled={disabled}
        className="sr-only"
        onChange={(e) => {
          const file = e.target.files?.[0];
          e.target.value = ""; // so choosing the same file again still works
          if (file) onFile(file);
        }}
      />
    </label>
  );
}
