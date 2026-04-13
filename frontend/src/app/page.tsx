"use client";

import { useQuery } from "@tanstack/react-query";
import Link from "next/link";

import { ErrorBox, Loading } from "@/components/ui/empty";
import { api } from "@/lib/api";

type Card = { label: string; value: number | string; href: string; tone?: string };

export default function DashboardPage() {
  const books = useQuery({ queryKey: ["books", { limit: 1 }], queryFn: () => api.listBooks({ limit: 1 }) });
  const members = useQuery({ queryKey: ["members", { limit: 1 }], queryFn: () => api.listMembers({ limit: 1 }) });
  const active = useQuery({
    queryKey: ["loans", { status: "active", limit: 1 }],
    queryFn: () => api.listLoans({ status: "active", limit: 1 }),
  });
  const overdue = useQuery({
    queryKey: ["loans", { overdue: true, limit: 1 }],
    queryFn: () => api.listLoans({ overdue: true, limit: 1 }),
  });

  if (books.isLoading || members.isLoading || active.isLoading || overdue.isLoading) {
    return <Loading />;
  }
  if (books.isError || members.isError || active.isError || overdue.isError) {
    return (
      <ErrorBox message="Failed to load dashboard data. Make sure the backend is running on http://localhost:8000." />
    );
  }

  const cards: Card[] = [
    { label: "Books", value: books.data?.total ?? 0, href: "/books" },
    { label: "Members", value: members.data?.total ?? 0, href: "/members" },
    { label: "Active loans", value: active.data?.total ?? 0, href: "/loans" },
    {
      label: "Overdue",
      value: overdue.data?.total ?? 0,
      href: "/loans?overdue=true",
      tone: (overdue.data?.total ?? 0) > 0 ? "text-red-600" : "text-gray-900",
    },
  ];

  return (
    <div>
      <h1 className="mb-6 text-2xl font-bold text-gray-900">Dashboard</h1>
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {cards.map((card) => (
          <Link
            key={card.label}
            href={card.href}
            className="rounded-lg border border-gray-200 bg-white p-5 shadow-sm transition-shadow hover:shadow"
          >
            <div className="text-xs font-medium uppercase tracking-wider text-gray-500">
              {card.label}
            </div>
            <div className={`mt-2 text-3xl font-bold ${card.tone ?? "text-gray-900"}`}>
              {card.value}
            </div>
          </Link>
        ))}
      </div>

      <div className="mt-8 rounded-lg border border-gray-200 bg-white p-6 shadow-sm">
        <h2 className="text-base font-semibold text-gray-900">Quick links</h2>
        <ul className="mt-3 space-y-2 text-sm">
          <li>
            <Link href="/books" className="text-brand-600 hover:text-brand-700">
              Manage books →
            </Link>
          </li>
          <li>
            <Link href="/members" className="text-brand-600 hover:text-brand-700">
              Manage members →
            </Link>
          </li>
          <li>
            <Link href="/loans" className="text-brand-600 hover:text-brand-700">
              Borrow &amp; return →
            </Link>
          </li>
          <li>
            <a
              href="http://localhost:8000/docs"
              target="_blank"
              rel="noreferrer"
              className="text-brand-600 hover:text-brand-700"
            >
              API docs (Swagger) ↗
            </a>
          </li>
        </ul>
      </div>
    </div>
  );
}
