import type { components } from "./schema";

export type ErrorEnvelope = components["schemas"]["ErrorEnvelope"];
export type ErrorDetail = { field?: string; issue?: string; matches?: string[] };

// Normalized result every server action returns to its form.
export type ActionResult =
  | { ok: true; id?: string }
  | { ok: false; code: string; message: string; details: ErrorDetail[] };

// Turn an API error envelope (or a network failure) into an ActionResult.
export function toActionError(error: unknown): Extract<ActionResult, { ok: false }> {
  const body = (error as Partial<ErrorEnvelope> | undefined)?.error;
  if (body && typeof body === "object" && "code" in body) {
    return {
      ok: false,
      code: String(body.code),
      message: String(body.message ?? "Request failed"),
      details: (Array.isArray(body.details) ? body.details : []) as ErrorDetail[],
    };
  }
  return {
    ok: false,
    code: "unavailable",
    message: "The backend is unreachable. Is `docker compose up` running?",
    details: [],
  };
}

// Entity IDs a 409 conflict points at, for linking to the existing record.
export function conflictMatches(result: ActionResult): string[] {
  if (result.ok || result.code !== "conflict") return [];
  return result.details.flatMap((d) => d.matches ?? []);
}
