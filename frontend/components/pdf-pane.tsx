"use client";

import { useEffect, useRef, useState } from "react";
import { Document, Page, pdfjs } from "react-pdf";
import "react-pdf/dist/Page/TextLayer.css";
import { findQuoteBoxes, type Box } from "@/lib/find-quote";

pdfjs.GlobalWorkerOptions.workerSrc = new URL(
  "pdfjs-dist/build/pdf.worker.min.mjs",
  import.meta.url,
).toString();

export type PdfTarget = { page: number; quote?: string };

type Props = {
  file: string | File;
  target: PdfTarget;
  onPageChange: (page: number) => void;
};

export default function PdfPane({ file, target, onPageChange }: Props) {
  const scroller = useRef<HTMLDivElement>(null);
  const page = useRef<HTMLDivElement>(null);
  const [width, setWidth] = useState(0);
  const [pageCount, setPageCount] = useState(0);
  // The boxes belong to one page, quote and width. For anything else they are out of date.
  const [marks, setMarks] = useState<{ key: string; boxes: Box[] }>({ key: "", boxes: [] });
  const key = `${target.page}|${target.quote ?? ""}|${width}`;
  const boxes = marks.key === key ? marks.boxes : [];

  useEffect(() => {
    const element = scroller.current;
    if (!element) return;
    const observer = new ResizeObserver(([entry]) => {
      setWidth(Math.min(Math.floor(entry.contentRect.width), 900));
    });
    observer.observe(element);
    return () => observer.disconnect();
  }, []);

  function mark() {
    const layer = page.current?.querySelector<HTMLElement>(".react-pdf__Page__textContent");
    if (!page.current || !layer || !layer.childElementCount) return;
    const found = target.quote ? findQuoteBoxes(page.current, layer, target.quote) : [];
    setMarks({ key, boxes: found });
    scroller.current?.scrollTo({ top: found.length ? Math.max(found[0].top - 140, 0) : 0 });
  }

  // Another quote on the page that is already open: the page is not drawn again, so mark it here.
  // eslint-disable-next-line react-hooks/exhaustive-deps
  useEffect(mark, [target.quote]);

  const go = (next: number) => onPageChange(Math.min(Math.max(next, 1), pageCount));

  return (
    <div className="flex h-full min-h-0 flex-col bg-desk">
      <div className="flex items-center justify-between gap-3 border-b border-line bg-ground px-3 py-2 sm:px-5">
        <PageButton label="Previous page" disabled={target.page <= 1} onClick={() => go(target.page - 1)}>
          <path d="M12.5 4 6 10l6.5 6" />
        </PageButton>
        <p className="font-medium" aria-live="polite">
          Page {target.page}
          {pageCount > 0 && <span className="text-ink-soft"> of {pageCount}</span>}
        </p>
        <PageButton
          label="Next page"
          disabled={!pageCount || target.page >= pageCount}
          onClick={() => go(target.page + 1)}
        >
          <path d="m7.5 4 6.5 6-6.5 6" />
        </PageButton>
      </div>

      <div className="min-h-0 flex-1 overflow-y-auto p-3 sm:p-6" tabIndex={0} aria-label="Policy document">
        <div ref={scroller} className="mx-auto w-full max-w-[900px]">
          {width > 0 && (
            <Document
              file={file}
              onLoadSuccess={({ numPages }) => setPageCount(numPages)}
              loading={<Note>Opening the document…</Note>}
              error={<Note>This document can&apos;t be shown here. Answers still work.</Note>}
            >
              <div ref={page} className="relative paper w-fit shadow-[0_14px_36px_-16px_rgba(20,22,59,0.5)]">
                <Page
                  pageNumber={target.page}
                  width={width}
                  renderAnnotationLayer={false}
                  onRenderTextLayerSuccess={mark}
                  loading={<div style={{ width, height: width * 1.41 }} />}
                />
                {boxes.map((box, i) => (
                  <span
                    key={`${key}-${i}`}
                    className="pdf-mark"
                    style={{
                      left: box.left - 3,
                      top: box.top - 1,
                      width: box.width + 6,
                      height: box.height + 2,
                      animationDelay: `${i * 0.18}s`,
                    }}
                  />
                ))}
              </div>
            </Document>
          )}
        </div>
      </div>
    </div>
  );
}

function Note({ children }: { children: React.ReactNode }) {
  return <p className="px-4 py-24 text-center text-lg text-ink-soft">{children}</p>;
}

function PageButton(props: {
  label: string;
  disabled: boolean;
  onClick: () => void;
  children: React.ReactNode;
}) {
  return (
    <button
      aria-label={props.label}
      disabled={props.disabled}
      onClick={props.onClick}
      className="grid size-11 place-items-center rounded-full hover:bg-desk disabled:opacity-25"
    >
      <svg viewBox="0 0 20 20" className="size-5" fill="none" stroke="currentColor" strokeWidth="2.5" aria-hidden>
        {props.children}
      </svg>
    </button>
  );
}
