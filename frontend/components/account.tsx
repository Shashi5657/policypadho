"use client";

import { AnimatePresence, motion } from "motion/react";
import Link from "next/link";
import { useState } from "react";
import { jsonBody, request, type Policy } from "@/lib/api";
import { saveAiKey } from "@/lib/ai-key";
import { useApp } from "./app-provider";
import { FavouriteButton } from "./favourite-button";
import { SiteHeader } from "./site-header";

const inputStyle =
  "mt-2 block min-h-13 w-full border-2 border-ink bg-ground px-4 text-lg focus-visible:outline-offset-1";

export function Account({ policies, forFavourites }: { policies: Policy[]; forFavourites: boolean }) {
  const { me } = useApp();
  return (
    <div className="min-h-dvh bg-field">
      <SiteHeader />
      <main className="mx-auto max-w-[1280px] px-5 pt-8 pb-20 sm:px-8 lg:pt-14">
        {me === undefined ? null : me ? (
          <SignedIn policies={policies} />
        ) : (
          <SignInForm forFavourites={forFavourites} />
        )}
      </main>
    </div>
  );
}

function SignInForm({ forFavourites }: { forFavourites: boolean }) {
  const { refresh } = useApp();
  const [isNew, setIsNew] = useState(forFavourites);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function submit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const data = Object.fromEntries(new FormData(event.currentTarget));
    setBusy(true);
    setError(null);
    try {
      await request(isNew ? "/sign-up" : "/sign-in", jsonBody("POST", data));
      await refresh();
    } catch (e) {
      setError((e as Error).message);
      setBusy(false);
    }
  }

  return (
    <div className="grid gap-12 lg:grid-cols-2 lg:gap-20">
      <div>
        <h1 className="text-[clamp(2.4rem,5.4vw,4.25rem)] leading-[0.98] font-extrabold tracking-[-0.035em] text-balance">
          {forFavourites ? "Keep your favourite policies" : "Pick up where you left off"}
        </h1>
        <p className="mt-6 max-w-[36rem] text-xl leading-relaxed">
          An account saves your favourite policies and gives you five free questions a day instead of two. You
          don&apos;t need one to look around.
        </p>
      </div>
      <form onSubmit={submit} className="bg-ground p-6 sm:p-9">
        <div className="grid grid-cols-2 border-b-2 border-line text-lg font-semibold" role="group" aria-label="Sign in or create an account">
          {[false, true].map((option) => (
            <button
              key={String(option)}
              type="button"
              aria-pressed={isNew === option}
              onClick={() => {
                setIsNew(option);
                setError(null);
              }}
              className="relative min-h-12 text-ink-soft aria-pressed:text-ink"
            >
              {option ? "Create account" : "Sign in"}
              {isNew === option && (
                <motion.span layoutId="form-tab" className="absolute inset-x-0 -bottom-0.5 h-1 bg-marker-deep" />
              )}
            </button>
          ))}
        </div>
        <label className="mt-7 block font-semibold">
          Email
          <input name="email" type="email" required autoComplete="email" className={inputStyle} />
        </label>
        <label className="mt-5 block font-semibold">
          Password
          <input
            name="password"
            type="password"
            required
            minLength={isNew ? 10 : undefined}
            autoComplete={isNew ? "new-password" : "current-password"}
            aria-describedby="password-help"
            className={inputStyle}
          />
        </label>
        <p id="password-help" className="mt-2 min-h-6 text-[15px] text-ink-soft">
          {isNew && "At least 10 characters. Use one you don't use anywhere else."}
        </p>
        <AnimatePresence>
          {error && (
            <motion.p
              role="alert"
              initial={{ opacity: 0, y: -6 }}
              animate={{ opacity: 1, y: 0 }}
              className="mt-3 border-l-4 border-exclusion bg-desk px-4 py-3 font-medium"
            >
              {error}
            </motion.p>
          )}
        </AnimatePresence>
        <button disabled={busy} className="mt-5 min-h-14 w-full bg-solid text-lg font-semibold text-on-solid disabled:opacity-50">
          {busy ? "One moment…" : isNew ? "Create account" : "Sign in"}
        </button>
      </form>
    </div>
  );
}

function SignedIn({ policies }: { policies: Policy[] }) {
  const { me, refresh } = useApp();
  if (!me) return null;
  const saved = policies.filter((p) => me.favourites.includes(p.id));
  return (
    <>
      <div className="flex flex-wrap items-end justify-between gap-6">
        <div className="min-w-0">
          <h1 className="text-[clamp(2.4rem,5.4vw,4.25rem)] leading-[0.98] font-extrabold tracking-[-0.035em]">
            Your favourites
          </h1>
          <p className="mt-4 truncate text-lg">Signed in as {me.email}</p>
        </div>
        <button
          onClick={async () => {
            await request("/sign-out", { method: "POST" }).catch(() => {});
            saveAiKey(null); // the next person at this computer must not find it
            await refresh();
          }}
          className="min-h-12 rounded-full border-2 border-ink px-6 font-semibold hover:bg-solid hover:text-on-solid"
        >
          Sign out
        </button>
      </div>
      {saved.length === 0 ? (
        <p className="mt-12 bg-ground px-6 py-12 text-xl sm:px-10">
          Nothing saved yet. Open the{" "}
          <Link href="/#policies" className="font-semibold text-link underline underline-offset-4">
            policy library
          </Link>{" "}
          and press the bookmark on a policy.
        </p>
      ) : (
        <ul className="mt-12 divide-y divide-line bg-ground">
          {saved.map((policy) => (
            <motion.li layout key={policy.id} className="flex items-center gap-3 py-3 pr-3 pl-6 sm:pl-9">
              <Link href={`/policy/${policy.id}`} className="min-w-0 flex-1 py-3 hover:underline">
                <span className="block text-2xl font-bold tracking-tight">{policy.insurer}</span>
                <span className="text-ink-soft">{policy.title}</span>
              </Link>
              <FavouriteButton id={policy.id} name={policy.title} />
            </motion.li>
          ))}
        </ul>
      )}
    </>
  );
}
