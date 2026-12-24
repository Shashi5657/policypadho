"use client";

import Link from "next/link";
import { useEffect, useRef, useState } from "react";
import { deleteUpload, uploadPolicy, type Info, type Upload } from "@/lib/api";
import { takePendingFile } from "@/lib/pending-file";
import { FileDrop } from "./file-drop";
import { PrivacyFacts } from "./privacy-facts";
import { SiteHeader } from "./site-header";
import { Workspace } from "./workspace";

const MAX_MB = 10;

export function YourPolicy({ info }: { info: Info | null }) {
  const [file, setFile] = useState<File | null>(null);
  const [upload, setUpload] = useState<Upload | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const started = useRef(false);

  async function send(next: File) {
    setError(null);
    setNotice(null);
    if (next.size > MAX_MB * 1024 * 1024) {
      setError(`This file is too large. The limit is ${MAX_MB} MB.`);
      return;
    }
    setFile(next);
    try {
      setUpload(await uploadPolicy(next));
    } catch (e) {
      setFile(null);
      setError((e as Error).message);
    }
  }

  // A file dropped on the landing page. The ref stops React's double run in development.
  useEffect(() => {
    if (started.current) return;
    started.current = true;
    const pending = takePendingFile();
    // eslint-disable-next-line react-hooks/set-state-in-effect
    if (pending) void send(pending);
  }, []);

  // Leaving the page deletes the text from the server. "keepalive" lets the request finish.
  useEffect(() => {
    if (!upload) return;
    const remove = () => void deleteUpload(upload, { keepalive: true }).catch(() => {});
    window.addEventListener("pagehide", remove);
    return () => window.removeEventListener("pagehide", remove);
  }, [upload]);

  async function remove() {
    if (!upload) return;
    try {
      await deleteUpload(upload);
      setNotice("Your policy was deleted.");
    } catch {
      setNotice(`Your policy could not be deleted now. It expires by itself after ${upload.expires_in_minutes} minutes.`);
    }
    setUpload(null);
    setFile(null);
  }

  if (upload && file) {
    return (
      <Workspace
        documentId={upload.id}
        token={upload.token}
        name="Your policy"
        subtitle={file.name}
        file={file}
        actions={
          <button
            onClick={remove}
            className="rounded-full border-2 border-ink px-4 py-2 hover:bg-solid hover:text-on-solid"
          >
            Delete and leave
          </button>
        }
      />
    );
  }

  return (
    <div className="min-h-dvh bg-field">
      <SiteHeader />
      <main className="mx-auto grid max-w-[1280px] gap-12 px-5 pt-10 pb-20 sm:px-8 lg:grid-cols-2 lg:gap-20 lg:pt-16">
        <div>
          <h1 className="text-[clamp(2.4rem,5.4vw,4.25rem)] leading-[0.98] font-extrabold tracking-[-0.035em] text-balance">
            Ask about your own policy
          </h1>
          <PrivacyFacts info={info} className="mt-8" />
          <p className="mt-8 text-lg">
            Only want to look around?{" "}
            <Link href="/#policies" className="font-semibold underline decoration-2 underline-offset-4">
              Try a listed policy
            </Link>
          </p>
        </div>
        <div>
          {file ? (
            <div role="status" className="relative overflow-hidden bg-ground px-7 py-9">
              <p className="text-xl font-bold">Checking and reading your policy</p>
              <p className="mt-1 truncate text-ink-soft">{file.name}</p>
              <div className="mt-7 space-y-3" aria-hidden>
                {[100, 94, 98, 88, 96, 55].map((width, i) => (
                  <div key={i} className="relative h-3.5 overflow-hidden bg-desk" style={{ width: `${width}%` }}>
                    <span
                      className="absolute inset-y-0 left-0 w-1/3 bg-marker"
                      style={{ animation: `reading 1.8s ${i * 0.2}s ease-in-out infinite backwards` }}
                    />
                  </div>
                ))}
              </div>
              <p className="mt-7">A long policy can take up to half a minute.</p>
            </div>
          ) : (
            <>
              <FileDrop onFile={send} />
              {error && (
                <p
                  role="alert"
                  // On a phone the message is below the screen, so bring it into view.
                  ref={(element) => element?.scrollIntoView({ block: "center", behavior: "smooth" })}
                  className="mt-5 bg-ground px-6 py-5 text-lg font-medium">
                  {error}
                </p>
              )}
              {notice && (
                <p role="status" className="mt-5 text-lg font-semibold">
                  {notice}
                </p>
              )}
            </>
          )}
        </div>
      </main>
    </div>
  );
}
