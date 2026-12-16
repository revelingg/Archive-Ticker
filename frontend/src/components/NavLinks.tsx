"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

// Primary nav (FRONTEND_DESIGN_SYSTEM.md §4). Unbuilt sections stay visible but inert until their milestone.
const NAV: { label: string; href?: string; milestone?: string }[] = [
  { label: "Briefing", href: "/" },
  { label: "Index", href: "/index" },
  { label: "Catalog", href: "/catalog" },
  { label: "Discoveries", milestone: "M6" },
  { label: "Watchlists", milestone: "M7" },
  { label: "Sources", href: "/sources" },
];

const isActive = (path: string, href: string) => (href === "/" ? path === "/" : path === href || path.startsWith(`${href}/`));

/** The active page streams in after prerender; the fallback is the same list with nothing marked. */
export function NavLinks() {
  return <NavList path={usePathname() ?? ""} />;
}

export function NavList({ path }: { path: string }) {
  return (
    <nav aria-label="Primary" className="border-t border-rule">
      <ul className="mx-auto flex max-w-[1440px] flex-wrap gap-x-8 gap-y-2 px-4 py-3 md:px-12">
        {NAV.map((item) => (
          <li key={item.label}>
            {item.href ? (
              <Link
                href={item.href}
                aria-current={isActive(path, item.href) ? "page" : undefined}
                className={`label hover:text-accent ${isActive(path, item.href) ? "underline underline-offset-4" : ""}`}
              >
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
  );
}
