import sanitizeHtml from "sanitize-html";
import { marked } from "marked";
export { analysisPlainText } from "./analysis-text";

// Sanitize AFTER Markdown conversion; Telegram HTML is never trusted raw input.
export function analysisHtml(text: string): string {
  return sanitizeHtml(marked.parse(text, { async: false, breaks: true }) as string, {
    allowedTags: ["p", "br", "strong", "b", "em", "i", "u", "s", "del", "blockquote", "code", "pre", "a", "h2", "h3", "h4", "ul", "ol", "li"],
    allowedAttributes: { a: ["href", "title", "rel"] },
    allowedSchemes: ["https", "http", "mailto"],
    allowProtocolRelative: false,
    transformTags: { h1: "h2", a: sanitizeHtml.simpleTransform("a", { rel: "noopener noreferrer" }) },
    disallowedTagsMode: "discard",
  });
}
