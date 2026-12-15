import Link from "next/link";

// Primary nav (FRONTEND_DESIGN_SYSTEM.md §4). Unbuilt sections are shown but inert until their milestone.
const NAV: { label: string; href?: string; milestone?: string }[] = [
  { label: "Briefing", milestone: "M5" },
  { label: "Index", milestone: "M5" },
  { label: "Catalog", href: "/catalog" },
  { label: "Discoveries", milestone: "M6" },
  { label: "Watchlists", milestone: "M7" },
  { label: "Sources", milestone: "M5" },
];

export function Masthead() {
  return (
    <header className="border-b-2 border-ink">
      <div className="mx-auto flex max-w-[1440px] items-baseline justify-between px-4 pt-6 pb-3 md:px-12">
        <Link href="/catalog" className="font-display text-3xl tracking-tight">
          Archive Ticker
        </Link>
        <span className="label text-ink-muted">Local MVP</span>
      </div>
      <nav aria-label="Primary" className="border-t border-rule">
        <ul className="mx-auto flex max-w-[1440px] flex-wrap gap-x-8 gap-y-2 px-4 py-3 md:px-12">
          {NAV.map((item) => (
            <li key={item.label}>
              {item.href ? (
                <Link href={item.href} className="label hover:text-accent">
                  {item.label}
                </Link>
              ) : (
                <span className="label text-ink-muted/60" title={`Arrives in ${item.milestone}`} aria-disabled="true">
                  {item.label}
                </span>
              )}
            </li>
          ))}
        </ul>
      </nav>
    </header>
  );
}
