"use server";

import { revalidatePath } from "next/cache";
import { api } from "@/lib/api/client";
import { type ActionResult, toActionError } from "@/lib/api/errors";

// Local MVP: no login (D-008). The backend resolves the owner and workspace for every request.

const splitList = (value: FormDataEntryValue | null) =>
  String(value ?? "")
    .split(",")
    .map((s) => s.trim())
    .filter(Boolean);

export async function createEntity(_prev: ActionResult | null, form: FormData): Promise<ActionResult> {
  try {
    const { data, error } = await api.POST("/api/v1/entities", {
      body: {
        canonical_name: String(form.get("canonical_name") ?? "").trim(),
        entity_type: String(form.get("entity_type") ?? "designer"),
        aliases: splitList(form.get("aliases")),
        keywords: splitList(form.get("keywords")).map((keyword) => ({ keyword, language: "en" })),
        monitoring: true,
      },
    });
    if (error || !data) return toActionError(error);
    revalidatePath("/catalog");
    return { ok: true, id: data.id };
  } catch (e) {
    return toActionError(e);
  }
}

export async function addAlias(entityId: string, _prev: ActionResult | null, form: FormData): Promise<ActionResult> {
  try {
    const { error } = await api.POST("/api/v1/entities/{id}/aliases", {
      params: { path: { id: entityId } },
      body: { alias: String(form.get("alias") ?? "").trim() },
    });
    if (error) return toActionError(error);
    revalidatePath(`/catalog/${entityId}`);
    revalidatePath("/catalog"); // a new alias changes catalog search results
    return { ok: true };
  } catch (e) {
    return toActionError(e);
  }
}

export async function addKeyword(entityId: string, _prev: ActionResult | null, form: FormData): Promise<ActionResult> {
  try {
    const { error } = await api.POST("/api/v1/entities/{id}/keywords", {
      params: { path: { id: entityId } },
      body: { keyword: String(form.get("keyword") ?? "").trim(), language: "en" },
    });
    if (error) return toActionError(error);
    revalidatePath(`/catalog/${entityId}`);
    return { ok: true };
  } catch (e) {
    return toActionError(e);
  }
}

export async function setMonitoring(entityId: string, monitoring: boolean): Promise<ActionResult> {
  try {
    const { error } = await api.PATCH("/api/v1/entities/{id}", {
      params: { path: { id: entityId } },
      body: { monitoring },
    });
    if (error) return toActionError(error);
    revalidatePath(`/catalog/${entityId}`);
    revalidatePath("/catalog");
    return { ok: true };
  } catch (e) {
    return toActionError(e);
  }
}
