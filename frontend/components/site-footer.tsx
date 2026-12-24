import { Logo } from "./site-header";

export function SiteFooter() {
  return (
    <footer className="bg-ground">
      <div className="mx-auto grid max-w-[1280px] gap-8 px-5 py-14 sm:px-8 md:grid-cols-[auto_1fr] md:gap-20">
        <Logo />
        <p className="max-w-[70ch] leading-relaxed text-ink-soft md:justify-self-end">
          PolicyPadho explains documents. It does not sell, rank or recommend insurance, and it is not
          affiliated with any insurer. Answers are not a final coverage decision: your insurer decides
          claims. Always check the policy and schedule you were given.
        </p>
      </div>
    </footer>
  );
}
