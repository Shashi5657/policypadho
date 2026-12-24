import Link from "next/link";
import { SiteHeader } from "@/components/site-header";

export default function NotFound() {
  return (
    <div className="min-h-dvh bg-field">
      <SiteHeader />
      <main className="mx-auto max-w-[1280px] px-5 pt-20 sm:px-8">
        <h1 className="max-w-[18ch] text-[clamp(2.4rem,6vw,4.5rem)] leading-none font-extrabold tracking-[-0.035em]">
          This page isn&apos;t in our files
        </h1>
        <p className="mt-6 max-w-[40ch] text-xl">The policy may have been replaced by a newer version.</p>
        <Link href="/#policies" className="mt-8 inline-block rounded-full bg-solid px-7 py-4 text-lg font-semibold text-on-solid">
          See all policies
        </Link>
      </main>
    </div>
  );
}
