import type { Metadata } from "next";
import { MotionConfig } from "motion/react";
import "@fontsource-variable/schibsted-grotesk";
import "@fontsource-variable/newsreader";
import "./globals.css";
import { AppProvider } from "@/components/app-provider";
import { THEME_SCRIPT } from "@/lib/theme";

export const metadata: Metadata = {
  title: "PolicyPadho: ask your insurance policy",
  description:
    "Ask a question about an insurance policy in plain language and see the exact page and clause behind the answer.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    // The script below sets data-theme before React starts, so React must accept the difference.
    <html lang="en" suppressHydrationWarning>
      <head>
        <script dangerouslySetInnerHTML={{ __html: THEME_SCRIPT }} />
      </head>
      <body className="antialiased">
        {/* "user" turns movement off for people who asked their device for less motion. */}
        <MotionConfig reducedMotion="user">
          <AppProvider>{children}</AppProvider>
        </MotionConfig>
      </body>
    </html>
  );
}
