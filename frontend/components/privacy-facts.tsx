import type { Info } from "@/lib/api";

const PROVIDERS: Record<string, string> = { groq: "Groq", gemini: "Google Gemini" };

export function PrivacyFacts({ info, className = "" }: { info: Info | null; className?: string }) {
  const provider = info ? (PROVIDERS[info.ai_provider] ?? info.ai_provider) : "an AI provider";
  const facts = [
    "Only insurance documents are accepted. Anything else is refused.",
    "The PDF itself is not kept. Its text is stored only while you use it.",
    `The text is deleted when you leave. If that fails, it expires after ${info?.upload_minutes ?? 60} minutes.`,
    `Parts of the text are sent to ${provider} to check the file and answer you. Hide your name, address and policy number first.`,
  ];
  return (
    <ul className={`max-w-[38rem] space-y-3 text-lg leading-snug ${className}`}>
      {facts.map((fact) => (
        <li key={fact} className="flex gap-3">
          <svg viewBox="0 0 20 20" className="mt-1 size-5 flex-none" aria-hidden>
            <path d="m3 11 5 5L17 4" fill="none" stroke="currentColor" strokeWidth="3" />
          </svg>
          {fact}
        </li>
      ))}
    </ul>
  );
}
