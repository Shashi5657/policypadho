"use client";

import { AnimatePresence, motion } from "motion/react";
import { useEffect, useRef, useState, useSyncExternalStore } from "react";
import { onAiKeyChange, readAiKey, saveAiKey, type Provider } from "@/lib/ai-key";

const PROVIDERS: Record<Provider, { name: string; url: string; host: string; steps: string[]; note: string }> = {
  groq: {
    name: "Groq",
    url: "https://console.groq.com/keys",
    host: "console.groq.com",
    steps: ["Sign in to Groq. An email address is enough.", "Press Create API Key and give it any name.", "Copy the key and paste it below."],
    note: "Groq shows a new key only once, so copy it before closing the window.",
  },
  gemini: {
    name: "Google AI Studio",
    url: "https://aistudio.google.com/apikey",
    host: "aistudio.google.com",
    steps: ["Sign in with a Google account.", "Press Create API key.", "Copy the key and paste it below."],
    note: "On Google's free plan, Google may use what you type to improve its products.",
  },
};

export function useAiKey() {
  return useSyncExternalStore(onAiKeyChange, readAiKey, () => null);
}

export function KeyDialog({ onClose }: { onClose: () => void }) {
  const dialog = useRef<HTMLDialogElement>(null);
  const saved = useAiKey();
  const [provider, setProvider] = useState<Provider>(saved?.provider ?? "groq");
  const [text, setText] = useState("");
  const info = PROVIDERS[provider];

  useEffect(() => dialog.current?.showModal(), []);

  return (
    <dialog
      ref={dialog}
      onClose={onClose}
      onClick={(e) => e.target === dialog.current && dialog.current.close()}
      aria-labelledby="key-title"
      className="m-auto w-[min(36rem,calc(100vw-2rem))] bg-ground p-0 text-ink shadow-2xl backdrop:bg-night/70 backdrop:backdrop-blur-sm"
    >
      <motion.div initial={{ y: 24, opacity: 0 }} animate={{ y: 0, opacity: 1 }} className="p-6 sm:p-9">
        <h2 id="key-title" className="text-3xl leading-tight font-extrabold tracking-tight">
          Keep asking with your own key
        </h2>
        <p className="mt-3 leading-relaxed text-ink-soft">
          Each answer uses a paid AI service. Both services below have a free plan, and getting a key takes
          about two minutes.
        </p>

        {saved ? (
          <div className="mt-6 flex flex-wrap items-center justify-between gap-4 bg-desk px-5 py-4">
            <p className="font-semibold">Using your {PROVIDERS[saved.provider].name} key</p>
            <button
              onClick={() => saveAiKey(null)}
              className="min-h-11 rounded-full border-2 border-ink px-5 font-semibold hover:bg-solid hover:text-on-solid"
            >
              Remove key
            </button>
          </div>
        ) : (
          <>
            <div className="mt-6 grid grid-cols-2 gap-2" role="group" aria-label="AI service">
              {(Object.keys(PROVIDERS) as Provider[]).map((id) => (
                <button
                  key={id}
                  aria-pressed={provider === id}
                  onClick={() => setProvider(id)}
                  className="min-h-12 border-2 border-line px-3 font-semibold transition-colors aria-pressed:border-ink aria-pressed:bg-marker aria-pressed:text-night"
                >
                  {PROVIDERS[id].name}
                </button>
              ))}
            </div>
            <AnimatePresence mode="wait" initial={false}>
              <motion.div
                key={provider}
                initial={{ opacity: 0, x: 14 }}
                animate={{ opacity: 1, x: 0 }}
                exit={{ opacity: 0, x: -14 }}
                transition={{ duration: 0.16 }}
              >
                <ol className="mt-6 list-decimal space-y-2 pl-6 text-lg marker:font-bold">
                  <li>
                    Open{" "}
                    <a href={info.url} target="_blank" rel="noreferrer" className="font-semibold text-link underline underline-offset-4">
                      {info.host}
                    </a>
                    .
                  </li>
                  {info.steps.map((step) => (
                    <li key={step}>{step}</li>
                  ))}
                </ol>
                <p className="mt-4 text-[15px] text-ink-soft">{info.note}</p>
              </motion.div>
            </AnimatePresence>
            <form
              className="mt-6 flex gap-2"
              onSubmit={(e) => {
                e.preventDefault();
                const key = text.trim();
                if (key.length < 20) return;
                saveAiKey({ provider, key });
                dialog.current?.close();
              }}
            >
              <label htmlFor="ai-key" className="sr-only">
                Your {info.name} key
              </label>
              <input
                id="ai-key"
                type="password"
                autoComplete="off"
                spellCheck={false}
                minLength={20}
                required
                value={text}
                onChange={(e) => setText(e.target.value)}
                placeholder={`Paste your ${info.name} key`}
                className="min-h-12 min-w-0 flex-1 border-2 border-ink bg-transparent px-4 text-lg placeholder:text-ink-soft"
              />
              <button className="min-h-12 bg-solid px-6 text-lg font-semibold text-on-solid">Use key</button>
            </form>
          </>
        )}

        <p className="mt-6 border-t border-line pt-5 text-[15px] leading-relaxed text-ink-soft">
          Your key stays in this browser tab and is gone when you close it. It passes through our server with
          each question, but we never save or log it.
        </p>
        <button onClick={() => dialog.current?.close()} className="mt-4 min-h-11 font-semibold underline underline-offset-4">
          Close
        </button>
      </motion.div>
    </dialog>
  );
}
