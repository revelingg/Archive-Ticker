import type { components } from "./schema";

type ErrorBody = components["schemas"]["ErrorBody"];
type RawDetail = ErrorBody["details"][number];

// A detail entry narrowed from the generated ErrorBody; unknown values are dropped, not trusted.
export type ErrorDetail = { field: string | null; issue: string | null; matches: string[] };

// Normalized result every server action returns to its form.
export type ActionResult =
  | { ok: true; id?: string }
  | { ok: false; code: string; message: string; details: ErrorDetail[] };

const str = (v: unknown) => (typeof v === "string" ? v : null);

function narrowDetail(raw: RawDetail): ErrorDetail {
  const matches = Array.isArray(raw.matches) ? raw.matches.filter((m): m is string => typeof m === "string") : [];
  return { field: str(raw.field), issue: str(raw.issue), matches };
}

function isErrorBody(v: unknown): v is ErrorBody {
  return typeof v === "object" && v !== null && typeof (v as ErrorBody).code === "string";
}

// Turn an API error envelope (or a network failure) into an ActionResult.
export function toActionError(error: unknown): Extract<ActionResult, { ok: false }> {
  const body = typeof error === "object" && error !== null ? (error as { error?: unknown }).error : undefined;
  if (isErrorBody(body)) {
    const details = Array.isArray(body.details)
      ? body.details.filter((d): d is RawDetail => typeof d === "object" && d !== null).map(narrowDetail)
      : [];
    return { ok: false, code: body.code, message: str(body.message) ?? "Request failed", details };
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
  return result.details.flatMap((d) => d.matches);
}
