import type { QuoteMessage } from "#internal/types/index.generated.js";

export function parseQuote(raw: string): QuoteMessage {
  const value: unknown = JSON.parse(raw);
  if (typeof value !== "object" || value === null || !("id" in value) || !("text" in value) ||
      typeof value.id !== "string" || typeof value.text !== "string") throw new Error("invalid quote");
  return {id: value.id, text: value.text};
}
