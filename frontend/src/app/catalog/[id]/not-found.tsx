import Link from "next/link";

export default function NotFound() {
  return (
    <div className="space-y-4">
      <p className="label text-ink-muted">Not found</p>
      <h1 className="font-display text-4xl">No such entity in your catalog</h1>
      <Link href="/catalog" className="label underline">← Back to catalog</Link>
    </div>
  );
}
