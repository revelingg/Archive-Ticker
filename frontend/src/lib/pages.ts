// Read results and cursor pagination, kept free of server-only imports so they can be unit-tested.

export type Read<T> = { ok: true; data: T } | { ok: false; status?: number; message: string };
type Page<T> = { items: T[]; page: { next_cursor?: string | null } };

/**
 * Follow every cursor and return all items. If any page fails, the whole read fails: a partial
 * board could rank the wrong items first, so it is not shown as complete.
 */
export async function collectAll<T>(fetchPage: (cursor?: string) => Promise<Read<Page<T>>>, maxPages = 50): Promise<Read<T[]>> {
  const items: T[] = [];
  let cursor: string | undefined;
  for (let i = 0; i < maxPages; i++) {
    const res = await fetchPage(cursor);
    if (!res.ok) return { ok: false, status: res.status, message: `Page ${i + 1} failed to load: ${res.message}` };
    items.push(...res.data.items);
    cursor = res.data.page.next_cursor ?? undefined;
    if (!cursor) return { ok: true, data: items };
  }
  return { ok: false, message: `Stopped after ${maxPages} pages; the list may be incomplete.` };
}
