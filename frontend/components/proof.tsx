"use client";

import { motion } from "motion/react";

const CLAIMS = [
  { said: "Joint replacement surgery is covered up to ₹2,00,000", page: "Found on page 2" },
  { said: "Excluded until the expiry of 24 months", page: "Found on page 4" },
  { said: "There is no waiting period for this surgery", page: null },
];

export function Proof() {
  return (
    <section id="proof" className="scroll-mt-0 bg-night py-20 text-white sm:py-28">
      <div className="mx-auto grid max-w-[1280px] gap-14 px-5 sm:px-8 lg:grid-cols-[1fr_1.2fr] lg:items-center lg:gap-20">
        <div>
          <h2 className="text-[clamp(2rem,4.2vw,3.25rem)] leading-[1.03] font-extrabold tracking-[-0.03em] text-balance">
            Don&apos;t take our word for it
          </h2>
          <div className="mt-6 max-w-[36rem] space-y-4 text-lg leading-relaxed text-white/85">
            <p>
              AI can sound sure and still be wrong. So for every point it makes, it must copy the words
              from the policy. Our code then looks for those words in the document.
            </p>
            <p>
              If they are there, you see them with their page. If they are not, the point is removed
              before you see it. Read the clause yourself: AI can still misunderstand real words.
            </p>
          </div>
        </div>

        <ul className="space-y-4">
          {CLAIMS.map((claim, i) => (
            <li
              key={claim.said}
              className={`grid gap-2 px-6 py-5 sm:grid-cols-[1fr_auto] sm:items-center sm:gap-8 sm:px-8 sm:py-6 ${
                claim.page ? "paper" : "border-2 border-dashed border-white/40"
              }`}
            >
              <span className="relative font-doc text-xl leading-snug sm:text-[1.4rem]">
                <span className="relative">
                  {claim.said}
                  {!claim.page && (
                    <motion.span
                      aria-hidden
                      initial={{ scaleX: 0 }}
                      whileInView={{ scaleX: 1 }}
                      viewport={{ once: true, amount: 1 }}
                      transition={{ delay: 0.9, duration: 0.5 }}
                      className="absolute inset-x-0 top-1/2 h-[3px] origin-left bg-marker"
                    />
                  )}
                </span>
              </span>
              <motion.span
                initial={{ scale: 0.85 }}
                whileInView={{ scale: 1 }}
                viewport={{ once: true }}
                transition={{ delay: 0.2 + i * 0.25, type: "spring", stiffness: 260, damping: 14 }}
                className={`w-fit px-3 py-1.5 text-[15px] font-semibold ${
                  claim.page ? "bg-marker text-night" : "text-marker"
                }`}
              >
                {claim.page ?? "Not in the policy. Removed."}
              </motion.span>
            </li>
          ))}
        </ul>
      </div>
    </section>
  );
}
