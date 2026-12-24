"use client";

import { motion } from "motion/react";
import type { Answer, Point, PointKind } from "@/lib/api";
import type { PdfTarget } from "./pdf-pane";

const KINDS: Record<PointKind, { label: string; color: string }> = {
  covered: { label: "Covered", color: "bg-covered" },
  waiting_period: { label: "Waiting period", color: "bg-waiting" },
  exclusion: { label: "Not covered", color: "bg-exclusion" },
  limit: { label: "Limit", color: "bg-limit" },
  co_payment: { label: "You pay a share", color: "bg-limit" },
  condition: { label: "Condition", color: "bg-ink" },
  information: { label: "Good to know", color: "bg-ink-soft" },
};

/** "SECTION C > 1. Waiting Periods > b. Specified Disease" -> its last part. */
const shortClause = (clause: string) => clause.split(" > ").at(-1) ?? "";

type Props = {
  answer?: Answer; // missing while the answer is still being made
  points: Point[];
  status: string;
  target: PdfTarget;
  onShow: (target: PdfTarget) => void;
};

export function AnswerCard({ answer, points, status, target, onShow }: Props) {
  return (
    <div>
      {answer ? <Summary text={answer.summary} /> : <Reading status={status} />}

      {points.length > 0 && (
        <ul className="mt-5 space-y-3">
          {points.map((point, i) => (
            <motion.li
              key={i}
              initial={{ y: 14, opacity: 0 }}
              animate={{ y: 0, opacity: 1 }}
              transition={{ delay: answer ? 0.08 * i : 0, duration: 0.35 }}
            >
              <PointButton
                point={point}
                open={target.page === point.page && target.quote === point.quote}
                onShow={onShow}
              />
            </motion.li>
          ))}
        </ul>
      )}

      {answer && answer.removed_points > 0 && (
        <p className="mt-4 text-[15px] text-ink-soft">
          {answer.removed_points === 1 ? "1 point was" : `${answer.removed_points} points were`} removed
          because the words were not found in the policy.
        </p>
      )}
      {answer?.status === "answered" && (
        <p className="mt-4 text-[15px] leading-relaxed text-ink-soft">{answer.disclaimer}</p>
      )}
    </div>
  );
}

/** The summary, appearing word by word. Screen readers get it as one sentence. */
function Summary({ text }: { text: string }) {
  return (
    <p className="text-[1.35rem] leading-snug font-bold tracking-tight">
      <span className="sr-only">{text}</span>
      <span aria-hidden>
        {text.split(" ").map((word, i) => (
          <motion.span
            key={i}
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            transition={{ delay: i * 0.028, duration: 0.2 }}
          >
            {word}{" "}
          </motion.span>
        ))}
      </span>
    </p>
  );
}

/** Lines of text with a marker moving over them, while the backend works. */
function Reading({ status }: { status: string }) {
  return (
    <div role="status" className="max-w-[30rem]">
      <p className="text-lg font-semibold">{status}</p>
      <div className="mt-4 space-y-2.5" aria-hidden>
        {[100, 92, 60].map((width, i) => (
          <div key={i} className="relative h-3.5 overflow-hidden bg-desk" style={{ width: `${width}%` }}>
            <span
              className="absolute inset-y-0 left-0 w-1/3 bg-marker"
              style={{ animation: `reading 1.6s ${i * 0.22}s ease-in-out infinite backwards` }}
            />
          </div>
        ))}
      </div>
    </div>
  );
}

function PointButton({ point, open, onShow }: { point: Point; open: boolean; onShow: Props["onShow"] }) {
  const kind = KINDS[point.kind];
  return (
    <button
      aria-pressed={open}
      onClick={() => onShow({ page: point.page, quote: point.quote })}
      className={`block w-full border-2 bg-ground px-5 py-4 text-left transition-colors ${
        open ? "border-ink" : "border-line hover:border-ink-soft"
      }`}
    >
      <span className="flex items-center gap-2 text-[15px] font-semibold">
        <span className={`size-3 rounded-full ${kind.color}`} />
        {kind.label}
      </span>
      <span className="mt-1.5 block text-[17px] leading-snug">{point.text}</span>
      <span className="mt-3 block font-doc text-[17px] leading-relaxed text-ink/85">
        <span className={open ? "marked marked-sweep" : ""}>“{point.quote}”</span>
      </span>
      <span className="mt-3 block text-[15px] font-semibold text-link">
        Page {point.page}
        {point.clause && <span className="font-normal text-ink-soft">, {shortClause(point.clause)}</span>}
      </span>
    </button>
  );
}
