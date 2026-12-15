import { redirect } from "next/navigation";

// The Briefing arrives in M5; until then the catalog is the home page.
export default function Home() {
  redirect("/catalog");
}
