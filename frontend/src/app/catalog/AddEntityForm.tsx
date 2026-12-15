"use client";

import Link from "next/link";
import { useActionState } from "react";
import { conflictMatches, type ActionResult } from "@/lib/api/errors";
import { ENTITY_TYPES, typeLabel } from "@/lib/taxonomy";
import { createEntity } from "./actions";

// Workflow W6: add an entity with aliases and seed keywords.
export function AddEntityForm({ action = createEntity }: { action?: typeof createEntity }) {
  const [state, formAction, pending] = useActionState<ActionResult | null, FormData>(action, null);
  const matches = state ? conflictMatches(state) : [];

  return (
    <form action={formAction} className="grid gap-4 border-y border-rule py-6 md:grid-cols-12" aria-label="Add entity">
      <label className="md:col-span-4">
        <span className="label block text-ink-muted">Name</span>
        <input name="canonical_name" required className="mt-1 w-full border border-ink bg-surface px-3 py-2" />
      </label>
      <label className="md:col-span-2">
        <span className="label block text-ink-muted">Type</span>
        <select name="entity_type" defaultValue="designer" className="mt-1 w-full border border-ink bg-surface px-3 py-2">
          {ENTITY_TYPES.map((t) => (
            <option key={t} value={t}>
              {typeLabel(t)}
            </option>
          ))}
        </select>
      </label>
      <label className="md:col-span-3">
        <span className="label block text-ink-muted">Aliases (comma-separated)</span>
        <input name="aliases" className="mt-1 w-full border border-ink bg-surface px-3 py-2" />
      </label>
      <label className="md:col-span-3">
        <span className="label block text-ink-muted">Seed keywords (comma-separated)</span>
        <input name="keywords" className="mt-1 w-full border border-ink bg-surface px-3 py-2" />
      </label>
      <div className="flex items-center gap-4 md:col-span-12">
        <button
          type="submit"
          disabled={pending}
          className="label border border-ink bg-ink px-6 py-3 text-paper active:scale-[0.98] disabled:opacity-50"
        >
          {pending ? "Saving…" : "Add entity"}
        </button>
        <div aria-live="polite" className="text-sm">
          {state?.ok && state.id ? (
            <span>
              Saved. <Link href={`/catalog/${state.id}`} className="underline">Open profile</Link>
            </span>
          ) : null}
          {state && !state.ok ? (
            <span role="alert" className="text-error">
              {state.code === "conflict" ? "Already in the catalog (by name or alias). " : `${state.message} `}
              {matches.map((id) => (
                <Link key={id} href={`/catalog/${id}`} className="underline">
                  View existing
                </Link>
              ))}
              {state.code === "validation_error"
                ? state.details.map((d) => [d.field, d.issue].filter(Boolean).join(": ")).join("; ")
                : null}
            </span>
          ) : null}
        </div>
      </div>
    </form>
  );
}
