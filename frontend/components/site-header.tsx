"use client";

import Link from "next/link";
import { useApp } from "./app-provider";
import { ThemeSwitch } from "./theme-switch";

export function Logo() {
  return (
    <Link href="/" className="flex items-center gap-2.5 text-xl font-bold tracking-tight">
      <svg viewBox="0 0 28 28" className="size-7 flex-none" aria-hidden>
        <path d="M4 2h14l6 6v18H4z" className="fill-ink" />
        <path d="M18 2v6h6z" className="fill-ground" opacity=".45" />
        <path d="M8 12h12M8 21h8" className="stroke-ground" strokeWidth="2" opacity=".6" />
        <path d="M7 16.5h14" stroke="#eec900" strokeWidth="4" />
      </svg>
      <span className="max-[430px]:sr-only">PolicyPadho</span>
    </Link>
  );
}

export function SiteHeader() {
  const { me } = useApp();
  const link = "hidden rounded-full px-4 py-2.5 hover:bg-ink/10";
  return (
    <header className="mx-auto flex w-full max-w-[1280px] items-center justify-between gap-3 px-5 py-5 sm:px-8">
      <Logo />
      <nav className="flex items-center gap-1.5 text-[15px] font-medium sm:gap-2">
        <Link href="/#policies" className={`${link} md:block`}>
          Policies
        </Link>
        <Link href="/#proof" className={`${link} lg:block`}>
          How answers are checked
        </Link>
        {me?.is_admin && (
          <Link href="/admin" className={`${link} sm:block`}>
            Admin
          </Link>
        )}
        <ThemeSwitch />
        <Link
          href="/account"
          className="rounded-full bg-solid px-4 py-2.5 whitespace-nowrap text-on-solid transition-transform hover:-translate-y-0.5 sm:px-5"
        >
          {me ? "Account" : "Sign in"}
        </Link>
      </nav>
    </header>
  );
}
