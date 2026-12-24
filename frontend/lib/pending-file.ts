/**
 * Hands a file dropped on the landing page to the upload page.
 * It lives only in this tab's memory: nothing is written to the browser's storage.
 */
let pending: File | null = null;

export function setPendingFile(file: File) {
  pending = file;
}

export function takePendingFile(): File | null {
  const file = pending;
  pending = null;
  return file;
}
