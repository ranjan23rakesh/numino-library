import type { Metadata } from "next";

import { Nav } from "@/components/layout/nav";
import { ErrorBoundary } from "@/components/ui/error-boundary";
import { Providers } from "@/lib/providers";

import "./globals.css";

export const metadata: Metadata = {
  title: "Neighborhood Library",
  description: "Manage books, members, and loans for your neighborhood library.",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en">
      <body>
        <Providers>
          <Nav />
          <main className="mx-auto max-w-6xl px-6 py-8">
            <ErrorBoundary>{children}</ErrorBoundary>
          </main>
        </Providers>
      </body>
    </html>
  );
}
