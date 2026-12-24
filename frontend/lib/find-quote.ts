/** Where a quote sits on a drawn PDF page, as one box per line, relative to `page`. */
export type Box = { left: number; top: number; width: number; height: number };

const isLetterOrDigit = /[\p{L}\p{N}]/u;
// Some PDFs do not name the letters of a joined sign, so "specified" is read as "speci\uFFFDed".
const isBroken = /[\uFFFD\u0001-\u0008\u000B\u000C\u000E-\u001F]/;
const BROKEN = "?";

/** The end of `wanted` in `plain` when it starts at `start`, or -1. A broken sign fits 0 to 3 letters. */
function endOfMatch(plain: string, wanted: string, start: number, from = 0): number {
  let at = start;
  for (let i = from; i < wanted.length; i++, at++) {
    if (plain[at] === BROKEN) {
      for (let letters = 0; letters <= 3; letters++) {
        const end = endOfMatch(plain, wanted, at + 1, i + letters);
        if (end !== -1) return end;
      }
      return -1;
    }
    if (plain[at] !== wanted[i]) return -1;
  }
  return at;
}

export function findInText(plain: string, wanted: string): [start: number, end: number] | null {
  const exact = plain.indexOf(wanted);
  if (exact !== -1) return [exact, exact + wanted.length];
  if (!plain.includes(BROKEN)) return null;
  for (let start = 0; start < plain.length; start++) {
    const end = endOfMatch(plain, wanted, start);
    if (end !== -1) return [start, end];
  }
  return null;
}

/**
 * The PDF text layer is many small elements, and one quote can run across several. So we join all
 * their letters into one string, find the quote there, and turn the result back into positions.
 */
export function findQuoteBoxes(page: HTMLElement, textLayer: HTMLElement, quote: string): Box[] {
  const places: { node: Text; offset: number }[] = [];
  let plain = "";
  const walker = document.createTreeWalker(textLayer, NodeFilter.SHOW_TEXT);
  for (let node = walker.nextNode() as Text | null; node; node = walker.nextNode() as Text | null) {
    for (let offset = 0; offset < node.data.length; offset++) {
      const letter = node.data[offset].toLowerCase();
      if (letter.length === 1 && isLetterOrDigit.test(letter)) {
        plain += letter;
        places.push({ node, offset });
      } else if (isBroken.test(letter)) {
        plain += BROKEN;
        places.push({ node, offset });
      }
    }
  }

  const wanted = [...quote.toLowerCase()].filter((c) => isLetterOrDigit.test(c)).join("");
  const found = wanted ? findInText(plain, wanted) : null;
  if (!found) return [];
  const [start, end] = found;

  const range = document.createRange();
  range.setStart(places[start].node, places[start].offset);
  const last = places[end - 1];
  range.setEnd(last.node, last.offset + 1);

  const origin = page.getBoundingClientRect();
  const lines: Box[] = [];
  for (const rect of range.getClientRects()) {
    if (rect.width < 1 || rect.height < 1) continue;
    const box = {
      left: rect.left - origin.left,
      top: rect.top - origin.top,
      width: rect.width,
      height: rect.height,
    };
    // Join pieces of the same line, so the marker is drawn once per line.
    const line = lines.find((l) => Math.abs(l.top - box.top) < box.height / 2);
    if (line) {
      const right = Math.max(line.left + line.width, box.left + box.width);
      line.left = Math.min(line.left, box.left);
      line.width = right - line.left;
    } else {
      lines.push(box);
    }
  }
  return lines;
}
