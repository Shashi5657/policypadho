"use client";

import { motion } from "motion/react";
import dynamic from "next/dynamic";
import { useEffect, useRef, useState } from "react";
import { ApiError, streamAnswer, type Answer, type Contact, type Point } from "@/lib/api";
import { AnswerCard } from "./answer-card";
import { useApp } from "./app-provider";
import { useAiKey } from "./key-dialog";
import type { PdfTarget } from "./pdf-pane";

// The PDF viewer needs browser features, so it is not rendered on the server.
const PdfPane = dynamic(() => import("./pdf-pane"), {
  ssr: false,
  loading: () => <div className="h-full bg-desk" />,
});

type Turn = {
  id: number;
  question: string;
  status: string;
  points: Point[]; // checked points that arrived so far
  answer?: Answer;
  error?: string;
  needsKey?: boolean;
};

const SUGGESTIONS = [
  "Is knee replacement surgery covered?",
  "What happens if I already have diabetes?",
  "Is pregnancy covered?",
  "What is the room rent limit?",
];

type Props = {
  documentId: string;
  token?: string;
  name: string;
  subtitle: string;
  file: string | File | null;
  readyQuestions?: string[];
  contact?: Contact | null;
  actions?: React.ReactNode;
};

export function Workspace({ documentId, token, name, subtitle, file, readyQuestions = [], contact, actions }: Props) {
  const { refresh, openKeyDialog } = useApp();
  const [turns, setTurns] = useState<Turn[]>([]);
  const [target, setTarget] = useState<PdfTarget>({ page: 1 });
  const [view, setView] = useState<"answers" | "document">("answers"); // small screens show one
  const latest = useRef<HTMLLIElement>(null);
  const busy = turns.some((t) => !t.answer && !t.error);

  useEffect(() => {
    latest.current?.scrollIntoView({ block: "start", behavior: "smooth" });
  }, [turns.length]);

  async function ask(question: string) {
    if (busy) return;
    const id = Date.now();
    setTurns((all) => [...all, { id, question, status: "Searching the policy…", points: [] }]);
    const update = (change: (turn: Turn) => Partial<Turn>) =>
      setTurns((all) => all.map((t) => (t.id === id ? { ...t, ...change(t) } : t)));

    let points: Point[] = [];
    const addPoint = (point: Point) => {
      if (points.length === 0) setTarget({ page: point.page, quote: point.quote });
      points = [...points, point];
    };
    try {
      let finished = false;
      for await (const event of streamAnswer(documentId, question, token)) {
        if (event.type === "reading") {
          update(() => ({ status: `Reading pages ${event.pages.join(", ")}…` }));
        } else if (event.type === "waiting") {
          update(() => ({ status: `The AI is busy. Continuing in ${event.seconds} seconds…` }));
        } else if (event.type === "point") {
          addPoint(event.point);
          update(() => ({ points, status: "Checking each quote against the policy…" }));
        } else if (event.type === "answer") {
          if (points.length === 0) event.answer.points.forEach(addPoint);
          update(() => ({ answer: event.answer }));
          finished = true;
        } else if (event.type === "error") {
          throw new ApiError(event.detail);
        }
      }
      if (!finished) throw new ApiError("The answer stopped early. Please ask again.");
    } catch (error) {
      update(() => ({
        error: (error as Error).message,
        needsKey: error instanceof ApiError && error.status === 429,
      }));
    }
    void refresh(); // the number of free questions left
  }

  function show(next: PdfTarget) {
    setTarget(next);
    setView("document");
  }

  return (
    <div className="flex h-dvh flex-col">
      <div className="flex flex-wrap items-center justify-between gap-x-6 gap-y-3 bg-field px-5 py-3 sm:px-8">
        <div className="min-w-0">
          <h1 className="truncate text-xl font-extrabold tracking-tight">{name}</h1>
          <p className="truncate text-[15px]">{subtitle}</p>
        </div>
        <div className="flex items-center gap-2 text-[15px] font-semibold">{actions}</div>
      </div>

      {file && (
        <div className="grid grid-cols-2 border-b border-line text-[15px] font-semibold lg:hidden">
          {(["answers", "document"] as const).map((v) => (
            <button
              key={v}
              aria-pressed={view === v}
              onClick={() => setView(v)}
              className="min-h-12 border-b-4 border-transparent aria-pressed:border-ink"
            >
              {v === "answers" ? "Answers" : `Document, page ${target.page}`}
            </button>
          ))}
        </div>
      )}

      <div className={`grid min-h-0 flex-1 grid-cols-[minmax(0,1fr)] ${file ? "lg:grid-cols-[minmax(0,1fr)_minmax(0,1.15fr)]" : ""}`}>
        <div className={`min-h-0 flex-col ${view === "answers" ? "flex" : "hidden lg:flex"}`}>
          <div className="min-h-0 flex-1 overflow-y-auto px-5 py-7 sm:px-8">
            {turns.length === 0 ? (
              <Empty onAsk={ask} readyQuestions={readyQuestions} contact={contact} />
            ) : (
              <ol className="mx-auto max-w-[44rem] space-y-10" aria-live="polite">
                {turns.map((turn, i) => (
                  <li key={turn.id} ref={i === turns.length - 1 ? latest : undefined} className="scroll-mt-7">
                    <p className="mb-5 ml-auto w-fit max-w-[85%] bg-solid px-5 py-3 text-lg text-on-solid">
                      {turn.question}
                    </p>
                    {turn.error ? (
                      <div role="alert" className="border-l-4 border-exclusion bg-desk px-5 py-5 text-lg">
                        <p>{turn.error}</p>
                        {turn.needsKey && (
                          <button
                            onClick={openKeyDialog}
                            className="mt-4 min-h-12 bg-solid px-6 font-semibold text-on-solid"
                          >
                            Add my own key
                          </button>
                        )}
                      </div>
                    ) : (
                      <AnswerCard
                        answer={turn.answer}
                        points={turn.answer?.points ?? turn.points}
                        status={turn.status}
                        target={target}
                        onShow={show}
                      />
                    )}
                  </li>
                ))}
              </ol>
            )}
          </div>
          <Composer busy={busy} onAsk={ask} />
        </div>

        {file && (
          <div className={`min-h-0 border-line lg:block lg:border-l ${view === "document" ? "" : "hidden"}`}>
            <PdfPane file={file} target={target} onPageChange={(page) => setTarget({ page })} />
          </div>
        )}
      </div>
    </div>
  );
}

type EmptyProps = {
  onAsk: (question: string) => void;
  readyQuestions: string[];
  contact?: Contact | null;
};

function Empty({ onAsk, readyQuestions, contact }: EmptyProps) {
  const questions = readyQuestions.length ? readyQuestions : SUGGESTIONS;
  return (
    <div className="mx-auto max-w-[44rem] pt-[6vh]">
      <h2 className="text-[clamp(1.8rem,3vw,2.6rem)] leading-[1.05] font-extrabold tracking-[-0.03em]">
        What do you want to know?
      </h2>
      <p className="mt-3 text-lg leading-relaxed text-ink-soft">
        {readyQuestions.length
          ? "These answers are ready and free to open. Or write your own question below."
          : "Ask as you would ask a friend. Choose one of these, or write your own below."}
      </p>
      <ul className="mt-8 border-t-2 border-ink">
        {questions.map((question, i) => (
          <motion.li
            key={question}
            initial={{ x: -16, opacity: 0 }}
            animate={{ x: 0, opacity: 1 }}
            transition={{ delay: i * 0.06, duration: 0.35 }}
            className="border-b border-line"
          >
            <button
              onClick={() => onAsk(question)}
              className="group flex min-h-16 w-full items-center justify-between gap-4 py-3 text-left text-xl font-semibold"
            >
              <span className="bg-[linear-gradient(var(--color-marker),var(--color-marker))] bg-[length:0%_80%] bg-[position:0_60%] bg-no-repeat px-1 transition-[background-size] duration-300 group-hover:bg-[length:100%_80%]">
                {question}
              </span>
              <svg
                viewBox="0 0 20 20"
                className="size-6 flex-none transition-transform group-hover:translate-x-1"
                fill="none"
                stroke="currentColor"
                strokeWidth="2.5"
                aria-hidden
              >
                <path d="M3 10h13m-6-6 6 6-6 6" />
              </svg>
            </button>
          </motion.li>
        ))}
      </ul>
      {contact && <ContactCard contact={contact} />}
    </div>
  );
}

/** Official contacts only. No person's private number, and no commission for us. */
function ContactCard({ contact }: { contact: Contact }) {
  return (
    <div className="mt-10 bg-desk px-6 py-5">
      <p className="font-semibold">Talk to {contact.name} directly</p>
      <p className="mt-2 flex flex-wrap gap-x-6 gap-y-2">
        {contact.helpline && (
          <a href={`tel:${contact.helpline.replace(/[^+\d]/g, "")}`} className="text-link underline underline-offset-4">
            {contact.helpline}
          </a>
        )}
        {contact.email && (
          <a href={`mailto:${contact.email}`} className="text-link underline underline-offset-4">
            {contact.email}
          </a>
        )}
        {contact.website && (
          <a href={contact.website} target="_blank" rel="noreferrer" className="text-link underline underline-offset-4">
            {new URL(contact.website).hostname}
          </a>
        )}
      </p>
    </div>
  );
}

function Composer({ busy, onAsk }: { busy: boolean; onAsk: (question: string) => void }) {
  const [text, setText] = useState("");
  const { questionsLeft, openKeyDialog } = useApp();
  const ownKey = useAiKey();
  const question = text.trim();
  const ready = question.length >= 3 && !busy;

  return (
    <form
      className="border-t border-line bg-ground px-5 py-4 sm:px-8"
      onSubmit={(e) => {
        e.preventDefault();
        if (!ready) return;
        onAsk(question);
        setText("");
      }}
    >
      <div className="mx-auto flex max-w-[44rem] items-center gap-2 border-2 border-ink p-1.5 pl-4 focus-within:shadow-[5px_5px_0_var(--color-marker)]">
        <label htmlFor="question" className="sr-only">
          Your question
        </label>
        <input
          id="question"
          value={text}
          maxLength={500}
          autoComplete="off"
          placeholder="Ask about this policy"
          onChange={(e) => setText(e.target.value)}
          className="min-w-0 flex-1 bg-transparent py-2 text-lg outline-none placeholder:text-ink-soft"
        />
        <button disabled={!ready} className="min-h-12 bg-solid px-6 text-lg font-semibold text-on-solid disabled:opacity-35">
          Ask
        </button>
      </div>
      <div className="mx-auto mt-2 flex max-w-[44rem] flex-wrap items-center justify-between gap-x-4 text-[15px] text-ink-soft">
        <span>
          {ownKey
            ? "Using your own key"
            : questionsLeft !== null &&
              `${questionsLeft} free ${questionsLeft === 1 ? "question" : "questions"} left today`}
        </span>
        <button type="button" onClick={openKeyDialog} className="min-h-9 font-semibold text-link underline underline-offset-4">
          {ownKey ? "Change or remove key" : "Use my own key"}
        </button>
      </div>
    </form>
  );
}
