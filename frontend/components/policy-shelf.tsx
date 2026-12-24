"use client";

import { AnimatePresence, motion } from "motion/react";
import Link from "next/link";
import { useState } from "react";
import type { Policy } from "@/lib/api";
import { useApp } from "./app-provider";
import { FavouriteButton } from "./favourite-button";

const SAMPLE_INSURER = "Example General";
const COMING_NEXT = ["Star Health", "Niva Bupa", "Care Health", "ICICI Lombard"];

// Solid cover colours, like the coloured folders in an insurance office.
const COVERS = ["bg-pen text-white", "bg-exclusion text-white", "bg-covered text-white", "bg-night text-white"];

const TABS = [
  { id: "health", label: "Health insurance" },
  { id: "term", label: "Term insurance" },
] as const;

export function PolicyShelf({ policies }: { policies: Policy[] | null }) {
  const [tab, setTab] = useState<(typeof TABS)[number]["id"]>("health");
  const { me } = useApp();
  // Favourites come first. The order of the rest does not change.
  const isFavourite = (p: Policy) => Number(me?.favourites.includes(p.id) ?? false);
  const shown = (policies ?? [])
    .filter((p) => p.category === tab)
    .sort((a, b) => isFavourite(b) - isFavourite(a));

  return (
    <section id="policies" className="scroll-mt-6 bg-ground py-20 sm:py-28">
      <div className="mx-auto max-w-[1280px] px-5 sm:px-8">
        <div className="flex flex-wrap items-end justify-between gap-6">
          <h2 className="max-w-[16ch] text-[clamp(2rem,4.2vw,3.25rem)] leading-[1.03] font-extrabold tracking-[-0.03em]">
            Open a policy and start asking
          </h2>
          <div role="tablist" aria-label="Type of insurance" className="flex rounded-full bg-desk p-1.5">
            {TABS.map((t) => (
              <button
                key={t.id}
                role="tab"
                aria-selected={tab === t.id}
                onClick={() => setTab(t.id)}
                className="relative min-h-11 rounded-full px-4 text-[15px] font-semibold sm:px-6"
              >
                {tab === t.id && (
                  <motion.span layoutId="tab" className="absolute inset-0 rounded-full bg-marker" />
                )}
                <span className={`relative ${tab === t.id ? "text-night" : ""}`}>{t.label}</span>
              </button>
            ))}
          </div>
        </div>

        <AnimatePresence mode="wait" initial={false}>
          <motion.div
            key={tab}
            role="tabpanel"
            initial={{ opacity: 0, y: 14 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -10 }}
            transition={{ duration: 0.2 }}
            className="mt-12"
          >
            {policies === null ? (
              <p className="bg-desk px-6 py-10 text-lg">
                The policy library can&apos;t be reached right now. Please try again in a minute.
              </p>
            ) : (
              <>
                {shown.length > 0 && (
                  <ul className="grid gap-x-7 gap-y-12 sm:grid-cols-2 lg:grid-cols-3">
                    {shown.map((policy, i) => (
                      <PolicyCover key={policy.id} policy={policy} color={COVERS[i % COVERS.length]} />
                    ))}
                  </ul>
                )}
                {tab === "health" ? (
                  <p className="mt-12 text-lg text-ink-soft">
                    Being added next: {COMING_NEXT.join(", ")}.
                  </p>
                ) : (
                  shown.length === 0 && (
                    <div className="grid gap-6 bg-desk px-6 py-12 sm:px-10 md:grid-cols-[1fr_auto] md:items-center">
                      <p className="max-w-[46ch] text-xl leading-relaxed">
                        Term policies are not in the library yet. If you have one, you can upload it and
                        ask about it today.
                      </p>
                      <Link
                        href="/your-policy"
                        className="w-fit rounded-full bg-solid px-6 py-3.5 font-semibold text-on-solid transition-transform hover:-translate-y-0.5"
                      >
                        Upload a term policy
                      </Link>
                    </div>
                  )
                )}
              </>
            )}
          </motion.div>
        </AnimatePresence>
      </div>
    </section>
  );
}

function PolicyCover({ policy, color }: { policy: Policy; color: string }) {
  const isSample = policy.insurer === SAMPLE_INSURER;
  return (
    <motion.li whileHover="open" className="relative">
      <Link href={`/policy/${policy.id}`} className="group block [perspective:1400px]">
        <div className="relative h-72">
          {/* The first page, seen when the cover lifts. */}
          <div className="absolute paper inset-0 border border-line p-7" aria-hidden>
            {[92, 78, 96, 60, 88, 94, 70, 84, 40].map((width, i) => (
              <span
                key={i}
                style={{ width: `${width}%` }}
                className={`mt-3 block h-2 ${i === 4 ? "bg-marker" : "bg-line/70"}`}
              />
            ))}
          </div>
          <motion.div
            variants={{ open: { rotateY: -32, x: -6 } }}
            transition={{ type: "spring", stiffness: 170, damping: 20 }}
            className={`absolute inset-0 flex origin-left flex-col justify-between p-7 shadow-[0_18px_34px_-18px_rgba(20,22,59,0.6)] ${color}`}
          >
            <p className="text-[15px] font-medium opacity-90">
              {isSample ? "Invented policy, safe to try" : `${policy.page_count} pages`}
            </p>
            <div>
              <p className="text-[2rem] leading-[1.02] font-extrabold tracking-tight">{policy.insurer}</p>
              <p className="mt-2 text-lg opacity-90">{policy.title}</p>
            </div>
          </motion.div>
        </div>
        <span className="mt-4 inline-block text-lg font-semibold underline decoration-marker-deep decoration-4 underline-offset-4 group-hover:decoration-ink">
          Ask this policy
        </span>
      </Link>
      <FavouriteButton
        id={policy.id}
        name={`${policy.insurer}, ${policy.title}`}
        className="absolute top-4 right-4 z-10 bg-white/15 text-white hover:bg-white/30"
      />
    </motion.li>
  );
}
