import "server-only";
import type { Read } from "../pages";
import { toActionError } from "./errors";

export type { Read };

/** Await an openapi-fetch call and normalize network failures and error envelopes into one shape. */
export async function read<T>(
  call: Promise<{ data?: T; error?: unknown; response: Response }>,
): Promise<Read<T>> {
  try {
    const res = await call;
    if (res.data !== undefined && !res.error) return { ok: true, data: res.data };
    return { ok: false, status: res.response.status, message: toActionError(res).message };
  } catch (e) {
    return { ok: false, message: toActionError(e).message };
  }
}
