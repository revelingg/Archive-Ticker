"use client";

import { useActionState, useTransition, useState } from "react";
import type { ActionResult } from "@/lib/api/errors";
import { addAlias, addKeyword, setMonitoring } from "../actions";

function Feedback({ state, conflict }: { state: ActionResult | null; conflict: string }) {
  if (!state) return null;
  if (state.ok) return <span className="text-sm">Added.</span>;
  return (
    <span role="alert" className="text-sm text-error">
      {state.code === "conflict" ? conflict : state.message}
    </span>
  );
}

// One-field add form shared by aliases and keywords.
function AddOne({
  label,
  name,
  conflict,
  action,
}: {
  label: string;
  name: string;
  conflict: string;
  action: (prev: ActionResult | null, form: FormData) => Promise<ActionResult>;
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
        <Feedback state={state} conflict={conflict} />
      </span>
    </form>
  );
}

export function AddAliasForm({ entityId }: { entityId: string }) {
  return (
    <AddOne
      label="New alias"
      name="alias"
      conflict="That name already belongs to another entity."
      action={addAlias.bind(null, entityId)}
    />
  );
}

export function AddKeywordForm({ entityId }: { entityId: string }) {
  return (
    <AddOne
      label="New keyword"
      name="keyword"
      conflict="That keyword is already linked."
      action={addKeyword.bind(null, entityId)}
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
