"use client";

import { useQuery } from "@tanstack/react-query";
import Link from "next/link";
import { useParams } from "next/navigation";

import { Badge } from "@/components/ui/badge";
import { ErrorBox, Loading } from "@/components/ui/empty";
import { TBody, TD, TH, THead, TR, Table } from "@/components/ui/table";
import { api } from "@/lib/api";
import { formatDateTime } from "@/lib/format";
import type { Loan } from "@/types/api";

function loanStatusBadge(loan: Loan) {
  if (loan.status === "returned") return <Badge variant="default">Returned</Badge>;
  if (loan.is_overdue) return <Badge variant="danger">Overdue</Badge>;
  return <Badge variant="success">Active</Badge>;
}

export default function MemberDetailPage() {
  const params = useParams();
  const memberId = Number(params?.id);

  const member = useQuery({
    queryKey: ["member", memberId],
    queryFn: () => api.getMember(memberId),
    enabled: Number.isFinite(memberId),
  });

  const loans = useQuery({
    queryKey: ["member", memberId, "loans"],
    queryFn: () => api.listMemberLoans(memberId, { limit: 100 }),
    enabled: Number.isFinite(memberId),
  });

  if (member.isLoading || loans.isLoading) return <Loading />;
  if (member.isError) return <ErrorBox message="Member not found" />;
  if (!member.data) return <ErrorBox message="Member not found" />;

  const m = member.data;
  const items = loans.data?.items ?? [];
  const active = items.filter((l) => l.status === "active");
  const returned = items.filter((l) => l.status === "returned");

  return (
    <div>
      <Link href="/members" className="mb-4 inline-block text-sm text-brand-600 hover:underline">
        ← Back to members
      </Link>
      <div className="mb-6 rounded-lg border border-gray-200 bg-white p-6 shadow-sm">
        <h1 className="text-2xl font-bold text-gray-900">{m.name}</h1>
        <div className="mt-2 space-y-1 text-sm text-gray-600">
          <div>Email: {m.email}</div>
          {m.phone && <div>Phone: {m.phone}</div>}
          <div>
            Status: <Badge>{m.status}</Badge>
          </div>
        </div>
      </div>

      <section className="mb-8">
        <h2 className="mb-3 text-lg font-semibold text-gray-900">
          Active loans ({active.length})
        </h2>
        {active.length === 0 ? (
          <div className="rounded-lg border border-dashed border-gray-300 bg-white p-6 text-center text-sm text-gray-500">
            No active loans.
          </div>
        ) : (
          <Table>
            <THead>
              <TR>
                <TH>Book</TH>
                <TH>Borrowed</TH>
                <TH>Due</TH>
                <TH>Status</TH>
              </TR>
            </THead>
            <TBody>
              {active.map((loan) => (
                <TR key={loan.id}>
                  <TD className="font-medium">Book #{loan.book_id}</TD>
                  <TD className="text-gray-600">{formatDateTime(loan.borrowed_at)}</TD>
                  <TD className="text-gray-600">{formatDateTime(loan.due_at)}</TD>
                  <TD>{loanStatusBadge(loan)}</TD>
                </TR>
              ))}
            </TBody>
          </Table>
        )}
      </section>

      <section>
        <h2 className="mb-3 text-lg font-semibold text-gray-900">
          History ({returned.length})
        </h2>
        {returned.length === 0 ? (
          <div className="rounded-lg border border-dashed border-gray-300 bg-white p-6 text-center text-sm text-gray-500">
            No past loans.
          </div>
        ) : (
          <Table>
            <THead>
              <TR>
                <TH>Book</TH>
                <TH>Borrowed</TH>
                <TH>Returned</TH>
              </TR>
            </THead>
            <TBody>
              {returned.map((loan) => (
                <TR key={loan.id}>
                  <TD className="font-medium">Book #{loan.book_id}</TD>
                  <TD className="text-gray-600">{formatDateTime(loan.borrowed_at)}</TD>
                  <TD className="text-gray-600">{formatDateTime(loan.returned_at)}</TD>
                </TR>
              ))}
            </TBody>
          </Table>
        )}
      </section>
    </div>
  );
}
