"use client";

import { motion } from "motion/react";
import { useRouter } from "next/navigation";
import { useApp } from "./app-provider";

/** A bookmark ribbon. Without an account it leads to the sign-in page. */
export function FavouriteButton({ id, name, className = "" }: { id: string; name: string; className?: string }) {
  const { me, toggleFavourite } = useApp();
  const router = useRouter();
  const on = me?.favourites.includes(id) ?? false;
  return (
    <motion.button
      whileTap={{ scale: 0.85 }}
      aria-pressed={on}
      aria-label={on ? `Remove ${name} from favourites` : `Add ${name} to favourites`}
      title={on ? "Remove from favourites" : "Add to favourites"}
      onClick={() => (me ? void toggleFavourite(id) : router.push("/account?why=favourites"))}
      className={`grid size-11 place-items-center rounded-full ${className}`}
    >
      <motion.svg
        viewBox="0 0 20 24"
        className="h-6"
        animate={{ y: on ? [0, -5, 0] : 0 }}
        transition={{ duration: 0.35 }}
        fill={on ? "currentColor" : "none"}
        stroke="currentColor"
        strokeWidth="2.2"
        strokeLinejoin="round"
        aria-hidden
      >
        <path d="M3 2h14v19l-7-5-7 5z" />
      </motion.svg>
    </motion.button>
  );
}
