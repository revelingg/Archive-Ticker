import "server-only";
import createClient from "openapi-fetch";
import type { paths } from "./schema";

// Server-side only: the browser never calls the backend directly (no CORS, no exposed URL).
export const API_BASE_URL = process.env.API_BASE_URL ?? "http://127.0.0.1:8000";

export const api = createClient<paths>({ baseUrl: API_BASE_URL, cache: "no-store" });
