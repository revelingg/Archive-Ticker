"use client";

import Link from "next/link";
import { useActionState, useTransition, useState } from "react";
import { conflictMatches, type ActionResult } from "@/lib/api/errors";
import { addAlias, addKeyword, setMonitoring } from "../actions";

type Action = (prev: ActionResult | null, form: FormData) => Promise<ActionResult>;

// linkMatches: conflict IDs are entity IDs (aliases) and can be linked; keyword IDs are not.
function Feedback({ state, conflict, linkMatches }: { state: ActionResult | null; conflict: string; linkMatches: boolean }) {
  if (!state) return null;
  if (state.ok) return <span className="text-sm">Added.</span>;
  const matches = linkMatches ? conflictMatches(state) : [];
  return (
    <span role="alert" className="text-sm text-error">
      {state.code === "conflict" ? conflict : state.message}
      {matches.map((id) => (
        <Link key={id} href={`/catalog/${id}`} className="ml-2 underline">
          View match
        </Link>
      ))}
    </span>
  );
}

// One-field add form shared by aliases and keywords.
function AddOne({
  label,
  name,
  conflict,
  linkMatches,
  action,
}: {
  label: string;
  name: string;
  conflict: string;
  linkMatches: boolean;
  action: Action;
}) {
  const [state, formAction, pending] = useActionState<ActionResult | null, FormData>(action, null);
  return (
    <form action={formAction} className="mt-3 flex flex-wrap items-end gap-3">
      <label>
        <span className="label block text-ink-muted">{label}</span>
        <input name={name} required className="mt-1 border border-ink bg-surface px-3 py-2" />
      </label>
      <button type="submit" disabled={pending} className="label border border-ink px-4 py-2 active:scale-[0.98] disabled:opacity-50">
        {pending ? "Adding…" : "Add"}
      </button>
      <span aria-live="polite">
        <Feedback state={state} conflict={conflict} linkMatches={linkMatches} />
      </span>
    </form>
  );
}

export function AddAliasForm({ entityId, action }: { entityId: string; action?: Action }) {
  return (
    <AddOne
      label="New alias"
      name="alias"
      conflict="That name is already used in the catalog (on this or another entity)."
      linkMatches
      action={action ?? addAlias.bind(null, entityId)}
    />
  );
}

export function AddKeywordForm({ entityId, action }: { entityId: string; action?: Action }) {
  return (
    <AddOne
      label="New keyword"
      name="keyword"
      conflict="That keyword is already linked to this entity."
      linkMatches={false}
      action={action ?? addKeyword.bind(null, entityId)}
    />
  );
}

// Workflow W3: pause or resume collection for this entity.
export function MonitoringToggle({ entityId, monitoring }: { entityId: string; monitoring: boolean }) {
  const [pending, startTransition] = useTransition();
  const [error, setError] = useState<string | null>(null);
  return (
    <div className="flex items-center gap-3">
      <button
        type="button"
        disabled={pending}
        aria-pressed={monitoring}
        onClick={() =>
          startTransition(async () => {
            const result = await setMonitoring(entityId, !monitoring);
            setError(result.ok ? null : result.message);
          })
        }
        className="label border border-ink px-4 py-2 active:scale-[0.98] disabled:opacity-50"
      >
        {monitoring ? "Pause monitoring" : "Resume monitoring"}
      </button>
      {error ? (
        <span role="alert" className="text-sm text-error">
          {error}
        </span>
      ) : null}
    </div>
  );
}
