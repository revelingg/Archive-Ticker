import Link from "next/link";

export default function DossierNotFound() {
  return (
    <div className="space-y-4 py-10">
      <p className="label text-ink-muted">Index / Dossier</p>
      <h1 className="font-display text-4xl">No such entity</h1>
      <p className="text-sm">This entity is not in the catalog. It may have been merged or removed.</p>
      <Link href="/index" className="label underline">
        Back to the index
      </Link>
    </div>
  );
}
