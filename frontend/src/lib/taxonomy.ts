// Entity types from SPECIFICATION.md §3.2 (keywords are a separate resource).
export const ENTITY_TYPES = [
  "designer",
  "collection",
  "garment",
  "product_model",
  "silhouette",
  "aesthetic",
  "material",
  "collaboration",
  "person",
] as const;

export const typeLabel = (t: string) => t.replace(/_/g, " ");
