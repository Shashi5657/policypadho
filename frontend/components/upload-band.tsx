"use client";

import { useRouter } from "next/navigation";
import { setPendingFile } from "@/lib/pending-file";
import { FileDrop } from "./file-drop";
import { PrivacyFacts } from "./privacy-facts";
import type { Info } from "@/lib/api";

export function UploadBand({ info }: { info: Info | null }) {
  const router = useRouter();
  return (
    <section className="bg-field py-20 sm:py-28">
      <div className="mx-auto grid max-w-[1280px] gap-12 px-5 sm:px-8 lg:grid-cols-2 lg:items-center lg:gap-20">
        <div>
          <h2 className="text-[clamp(2rem,4.2vw,3.25rem)] leading-[1.03] font-extrabold tracking-[-0.03em] text-balance">
            Your policy isn&apos;t here? Bring it.
          </h2>
          <PrivacyFacts info={info} className="mt-7" />
        </div>
        <FileDrop
          onFile={(file) => {
            setPendingFile(file);
            router.push("/your-policy");
          }}
        />
      </div>
    </section>
  );
}
