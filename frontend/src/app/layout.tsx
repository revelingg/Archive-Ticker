import type { Metadata } from "next";
import { Geist, Geist_Mono, Instrument_Serif } from "next/font/google";
import { Masthead } from "@/components/Masthead";
import "./globals.css";

// Type system: FRONTEND_DESIGN_SYSTEM.md §3 (all SIL OFL, self-hosted by next/font)
const geistSans = Geist({ variable: "--font-geist-sans", subsets: ["latin"] });
const geistMono = Geist_Mono({ variable: "--font-geist-mono", subsets: ["latin"] });
const display = Instrument_Serif({
  variable: "--font-instrument-serif",
  subsets: ["latin"],
  weight: "400",
});

export const metadata: Metadata = {
  title: "Archive Ticker",
  description: "Evidence-based trend intelligence for designer and archive fashion",
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html
      lang="en"
      className={`${geistSans.variable} ${geistMono.variable} ${display.variable} h-full antialiased`}
    >
      <body className="min-h-full flex flex-col">
        <Masthead />
        <main className="mx-auto w-full max-w-[1440px] flex-1 px-4 py-8 md:px-12">{children}</main>
      </body>
    </html>
  );
}
