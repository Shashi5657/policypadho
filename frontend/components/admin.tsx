"use client";

import { motion } from "motion/react";
import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import { jsonBody, request, type Contact, type Policy } from "@/lib/api";
import { SiteHeader } from "./site-header";

type Row = Policy & { contact: Contact | null; ready_count: number };
type Overview = {
  numbers: {
    policies: number;
    users: number;
    open_uploads: number;
    questions_today: number;
    questions_limit: number;
  };
  policies: Row[];
};

const input = "mt-1.5 block min-h-12 w-full border-2 border-line bg-ground px-3 text-base focus:border-ink";

export function Admin() {
  const [data, setData] = useState<Overview | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    try {
      setData(await request<Overview>("/admin"));
      setError(null);
    } catch (e) {
      setError((e as Error).message);
    }
  }, []);

  useEffect(() => {
    // eslint-disable-next-line react-hooks/set-state-in-effect
    void load();
  }, [load]);

  return (
    <div className="min-h-dvh bg-desk">
      <div className="bg-field">
        <SiteHeader />
        <div className="mx-auto max-w-[1280px] px-5 pt-6 pb-10 sm:px-8">
          <h1 className="text-[clamp(2.2rem,4.6vw,3.5rem)] leading-none font-extrabold tracking-[-0.035em]">
            Policy library
          </h1>
          {data && <Numbers numbers={data.numbers} />}
        </div>
      </div>
      <main className="mx-auto max-w-[1280px] px-5 py-10 sm:px-8">
        {error && (
          <p role="alert" className="bg-ground px-6 py-8 text-xl">
            {error}{" "}
            <Link href="/account" className="font-semibold text-link underline underline-offset-4">
              Go to sign in
            </Link>
          </p>
        )}
        {data && (
          <div className="grid gap-8 lg:grid-cols-[minmax(0,1fr)_23rem] lg:items-start">
            <ul className="space-y-4">
              {data.policies.map((policy) => (
                <PolicyRow key={policy.id} policy={policy} onChange={load} />
              ))}
              {data.policies.length === 0 && (
                <li className="bg-ground px-6 py-10 text-lg">No policies yet. Add the first one with the form.</li>
              )}
            </ul>
            <AddPolicy onAdded={load} />
          </div>
        )}
      </main>
    </div>
  );
}

function Numbers({ numbers }: { numbers: Overview["numbers"] }) {
  const share = Math.min(numbers.questions_today / numbers.questions_limit, 1);
  const simple = [
    ["Listed policies", numbers.policies],
    ["Accounts", numbers.users],
    ["Private uploads open now", numbers.open_uploads],
  ] as const;
  return (
    <dl className="mt-8 grid gap-8 sm:grid-cols-[1.6fr_1fr_1fr_1fr]">
      <div>
        <dt>Free questions used today</dt>
        <dd className="mt-1 text-4xl font-extrabold tracking-tight tabular-nums">
          {numbers.questions_today}
          <span className="text-xl font-medium"> of {numbers.questions_limit}</span>
        </dd>
        <div className="mt-3 h-3 bg-ink/15">
          <motion.div
            className="h-full origin-left bg-solid"
            initial={{ scaleX: 0 }}
            animate={{ scaleX: share }}
            transition={{ duration: 0.8, ease: "easeOut" }}
          />
        </div>
      </div>
      {simple.map(([label, value]) => (
        <div key={label}>
          <dt>{label}</dt>
          <dd className="mt-1 text-4xl font-extrabold tracking-tight tabular-nums">{value}</dd>
        </div>
      ))}
    </dl>
  );
}

function AddPolicy({ onAdded }: { onAdded: () => Promise<void> }) {
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState<{ ok: boolean; text: string } | null>(null);

  async function submit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = event.currentTarget;
    const body = new FormData(form);
    if (!body.get("source_url")) body.delete("source_url"); // empty is not a valid link
    setBusy(true);
    setMessage(null);
    try {
      await request("/admin/policies", { method: "POST", body });
      form.reset();
      setMessage({ ok: true, text: "Added. It is live in the library now." });
      await onAdded();
    } catch (e) {
      setMessage({ ok: false, text: (e as Error).message });
    }
    setBusy(false);
  }

  return (
    <form onSubmit={submit} className="space-y-4 bg-ground p-6 lg:sticky lg:top-6">
      <h2 className="text-2xl font-extrabold tracking-tight">Add a policy</h2>
      <label className="block font-semibold">
        Insurer
        <input name="insurer" required minLength={2} maxLength={80} className={input} />
      </label>
      <label className="block font-semibold">
        Policy name
        <input name="title" required minLength={2} maxLength={120} className={input} />
      </label>
      <label className="block font-semibold">
        Official PDF link
        <input name="source_url" type="url" placeholder="https://" className={input} />
      </label>
      <label className="block font-semibold">
        PDF file
        <input name="file" type="file" required accept="application/pdf,.pdf" className={`${input} py-2.5`} />
      </label>
      <p className="text-[15px] text-ink-soft">
        Health or term is found from the document. The same insurer and name replaces the old version.
      </p>
      {message && (
        <p role="status" className={`border-l-4 bg-desk px-4 py-3 ${message.ok ? "border-covered" : "border-exclusion"}`}>
          {message.text}
        </p>
      )}
      <button disabled={busy} className="min-h-13 w-full bg-solid text-lg font-semibold text-on-solid disabled:opacity-50">
        {busy ? "Checking and reading…" : "Add policy"}
      </button>
    </form>
  );
}

const CATEGORY = { health: "Health", term: "Term", other: "Other insurance" };

function PolicyRow({ policy, onChange }: { policy: Row; onChange: () => Promise<void> }) {
  const [open, setOpen] = useState(false);
  const [confirming, setConfirming] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function run(action: () => Promise<unknown>) {
    setError(null);
    try {
      await action();
      setOpen(false);
      setConfirming(false);
      await onChange();
    } catch (e) {
      setError((e as Error).message);
    }
  }

  return (
    <motion.li layout="position" className="bg-ground px-6 py-5">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div className="min-w-0">
          <Link href={`/policy/${policy.id}`} className="text-xl font-bold tracking-tight hover:underline">
            {policy.insurer}
          </Link>
          <p>{policy.title}</p>
          <p className="mt-1 text-[15px] text-ink-soft">
            {CATEGORY[policy.category]}, {policy.page_count} pages, {policy.ready_count} ready answers
          </p>
        </div>
        <div className="flex gap-2 text-[15px] font-semibold">
          <button onClick={() => setOpen(!open)} aria-expanded={open} className="min-h-11 rounded-full border-2 border-line px-4 hover:border-ink">
            {policy.contact ? "Edit contact" : "Add contact"}
          </button>
          <button onClick={() => setConfirming(true)} className="min-h-11 rounded-full border-2 border-line px-4 hover:border-exclusion">
            Delete
          </button>
        </div>
      </div>

      {confirming && (
        <div role="alert" className="mt-4 flex flex-wrap items-center gap-3 bg-desk px-5 py-4">
          <p className="mr-auto">Delete this policy for everyone? This cannot be undone.</p>
          <button onClick={() => setConfirming(false)} className="min-h-11 px-3 font-semibold underline underline-offset-4">
            Keep it
          </button>
          <button
            onClick={() => run(() => request(`/admin/policies/${policy.id}`, { method: "DELETE" }))}
            className="min-h-11 bg-exclusion px-5 font-semibold text-white"
          >
            Delete policy
          </button>
        </div>
      )}

      {open && (
        <form
          className="mt-5 grid gap-4 border-t border-line pt-5 sm:grid-cols-3"
          onSubmit={(e) => {
            e.preventDefault();
            const form = new FormData(e.currentTarget);
            const value = (name: string) => String(form.get(name) ?? "").trim() || null;
            const body = { website: value("website"), helpline: value("helpline"), email: value("email") };
            void run(() => request(`/admin/insurers/${encodeURIComponent(policy.insurer)}`, jsonBody("PUT", body)));
          }}
        >
          <label className="font-semibold">
            Website
            <input name="website" type="url" defaultValue={policy.contact?.website ?? ""} placeholder="https://" className={input} />
          </label>
          <label className="font-semibold">
            Official helpline
            <input name="helpline" defaultValue={policy.contact?.helpline ?? ""} maxLength={80} className={input} />
          </label>
          <label className="font-semibold">
            Official email
            <input name="email" type="email" defaultValue={policy.contact?.email ?? ""} className={input} />
          </label>
          <button className="min-h-12 bg-solid font-semibold text-on-solid sm:col-span-3 sm:w-fit sm:px-7">Save contact</button>
        </form>
      )}
      {error && (
        <p role="alert" className="mt-4 border-l-4 border-exclusion bg-desk px-4 py-3">
          {error}
        </p>
      )}
    </motion.li>
  );
}
