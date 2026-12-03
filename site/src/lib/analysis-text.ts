import { decodeHTML } from "entities";
// Plain text for React text nodes only; do not inject this as HTML.
export function analysisPlainText(text: string): string {
  return decodeHTML(text.replace(/<[^>]*>/g, "")).replace(/\*\*|__/g, "");
}
