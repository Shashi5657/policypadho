"use client";

import { AnimatePresence, motion } from "motion/react";
import Link from "next/link";
import { useEffect, useState } from "react";

type Example = {
  question: string;
  answer: string;
  source: string;
  page: number;
  heading: string;
  before: string;
  marked?: string;
  after: string;
};

// From the invented sample policy in backend/samples, so no insurer is misquoted here.
const EXAMPLES: Example[] = [
  {
    question: "Is knee surgery covered?",
    answer: "Yes, after a 24-month wait. The limit is ₹2,00,000 a year.",
    source: "Pages 2 and 4",
    page: 4,
    heading: "5.2 Specified Disease Waiting Period",
    before:
      "Expenses for any illness within 30 days from the policy start date are excluded, except claims arising from an accident.",
    marked:
      "Expenses for cataract, hernia and joint replacement surgery are excluded until the expiry of 24 months of continuous coverage.",
    after: "This does not apply to claims arising from an accident.",
  },
  {
    question: "My father is 65. What will he pay?",
    answer: "He pays 20% of each claim himself.",
    source: "Page 3",
    page: 3,
    heading: "Section D. Co-payment",
    before:
      "Room rent is payable up to 1% of the Sum Insured per day. If a more expensive room is chosen, all associated medical expenses are reduced in the same proportion.",
    marked:
      "Each claim for an Insured Person aged 61 years or above is subject to a co-payment of 20%.",
    after: "",
  },
  {
    question: "Is maternity covered?",
    answer: "I couldn't find this in your policy.",
    source: "No guess, no page",
    page: 5,
    heading: "Section F. Permanent Exclusions",
    before:
      "Expenses for cosmetic or plastic surgery are excluded, unless needed after an accident, burns or cancer.",
    after:
      "Expenses for injuries from professional participation in hazardous or adventure sports are excluded. The Policyholder must notify the Insurer within 48 hours of an emergency admission.",
  },
];

export function Hero() {
  const [index, setIndex] = useState(0);
  const [touched, setTouched] = useState(false);
  const example = EXAMPLES[index];

  // Plays by itself until the visitor chooses a question.
  useEffect(() => {
    if (touched || window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    const timer = setInterval(() => setIndex((i) => (i + 1) % EXAMPLES.length), 6500);
    return () => clearInterval(timer);
  }, [touched]);

  return (
    <section className="mx-auto grid w-full max-w-[1280px] gap-12 px-5 pt-8 pb-20 sm:px-8 lg:grid-cols-[1fr_1.05fr] lg:items-center lg:gap-16 lg:pt-12 lg:pb-28">
      <div className="min-w-0">
        <h1 className="text-[clamp(2.6rem,6.2vw,4.75rem)] leading-[0.98] font-extrabold tracking-[-0.035em] text-balance">
          Ask your policy. Read the clause.
        </h1>
        <p className="mt-6 max-w-[34rem] text-lg leading-relaxed sm:text-xl">
          Ask about an insurance policy in plain words. Every answer comes with the page and the exact
          words behind it, including the waiting periods and exclusions people find too late.
        </p>
        <div className="mt-8 flex flex-wrap gap-3">
          <Link
            href="#policies"
            className="rounded-full bg-solid px-7 py-4 text-lg font-semibold text-on-solid transition-transform hover:-translate-y-0.5 active:translate-y-0"
          >
            Choose a policy
          </Link>
          <Link
            href="/your-policy"
            className="rounded-full border-2 border-ink px-7 py-[0.9rem] text-lg font-semibold transition-colors hover:bg-solid hover:text-on-solid"
          >
            Upload yours
          </Link>
        </div>
      </div>

      <div className="min-w-0">
        <div className="flex flex-wrap gap-2" role="group" aria-label="Example questions">
          {EXAMPLES.map((item, i) => (
            <button
              key={item.question}
              aria-pressed={i === index}
              onClick={() => {
                setTouched(true);
                setIndex(i);
              }}
              className="min-h-11 rounded-full border-2 border-ink px-4 py-2 text-left text-[15px] font-semibold transition-colors hover:bg-ground aria-pressed:bg-solid aria-pressed:text-on-solid"
            >
              {item.question}
            </button>
          ))}
        </div>

        <div className="relative mt-8 h-[29rem] sm:h-[27rem]">
          {/* The rest of the document, under the open page. */}
          <div className="absolute inset-x-3 top-4 bottom-0 rotate-[2.4deg] bg-white/60 dark:bg-white/25 sm:inset-x-6" />
          <div className="absolute inset-x-3 top-3 bottom-1 -rotate-[1.4deg] bg-white/80 dark:bg-white/45 shadow-sm sm:inset-x-6" />
          <AnimatePresence initial={false}>
            <motion.article
              key={index}
              initial={{ y: 26, opacity: 0, rotate: 1.5 }}
              animate={{ y: 0, opacity: 1, rotate: 0 }}
              exit={{ x: "-38%", y: -20, rotate: -13, opacity: 0 }}
              transition={{ duration: 0.55, ease: [0.3, 0.9, 0.3, 1] }}
              className="absolute inset-x-3 top-2 bottom-2 paper overflow-hidden px-6 pt-6 shadow-[0_24px_50px_-18px_rgba(20,22,59,0.5)] sm:inset-x-6 sm:px-10 sm:pt-8"
            >
              <div className="flex justify-between border-b border-line pb-3 font-doc text-sm text-ink-soft">
                <span>Sample Shield, an invented policy</span>
                <span>Page {example.page}</span>
              </div>
              <div className="mt-5 space-y-3 font-doc text-[17px] leading-[1.5] text-ink/75 sm:text-lg">
                <p>{example.before}</p>
                <h2 className="font-semibold text-ink">{example.heading}</h2>
                {example.marked && (
                  <p className="text-ink">
                    <span className="marked marked-sweep">{example.marked}</span>
                  </p>
                )}
                {example.after && <p>{example.after}</p>}
              </div>
            </motion.article>
          </AnimatePresence>

          <motion.div
            key={`answer-${index}`}
            aria-live="polite"
            initial={{ y: 24, opacity: 0 }}
            animate={{ y: 0, opacity: 1 }}
            transition={{ delay: 0.75, duration: 0.4 }}
            className="absolute -bottom-6 left-0 z-10 max-w-[21rem] bg-night px-6 py-5 text-white shadow-xl"
          >
            <p className="text-lg leading-snug font-semibold">{example.answer}</p>
            <p className="mt-2 text-[15px] text-marker">{example.source}</p>
          </motion.div>
        </div>
      </div>
    </section>
  );
}
