"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";

import { BorrowForm } from "@/components/loans/borrow-form";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { EmptyState, ErrorBox, Loading } from "@/components/ui/empty";
import { Modal } from "@/components/ui/modal";
import { Pagination } from "@/components/ui/pagination";
import { TBody, TD, TH, THead, TR, Table } from "@/components/ui/table";
import { useToast } from "@/components/ui/toast";
import { ApiError, api } from "@/lib/api";
import { formatDateTime } from "@/lib/format";
import type { Loan, LoanCreate, LoanStatus } from "@/types/api";

const PAGE_SIZE = 20;

type Tab = "active" | "overdue" | "returned" | "all";

const TABS: { id: Tab; label: string }[] = [
  { id: "active", label: "Active" },
  { id: "overdue", label: "Overdue" },
  { id: "returned", label: "Returned" },
  { id: "all", label: "All" },
];

function statusBadge(loan: Loan) {
  if (loan.status === "returned") return <Badge variant="default">Returned</Badge>;
  if (loan.is_overdue) return <Badge variant="danger">Overdue</Badge>;
  return <Badge variant="success">Active</Badge>;
}

function queryForTab(tab: Tab): { status?: LoanStatus; overdue?: boolean } {
  switch (tab) {
    case "active":
      return { status: "active" };
    case "returned":
      return { status: "returned" };
    case "overdue":
      return { overdue: true };
    case "all":
    default:
      return {};
  }
}

export default function LoansPage() {
  const qc = useQueryClient();
  const { toast } = useToast();
  const [tab, setTab] = useState<Tab>("active");
  const [offset, setOffset] = useState(0);
  const [borrowOpen, setBorrowOpen] = useState(false);
  const [formError, setFormError] = useState<string | null>(null);

  const params = queryForTab(tab);
  const { data, isLoading, isError, error } = useQuery({
    queryKey: ["loans", params, offset],
    queryFn: () => api.listLoans({ ...params, limit: PAGE_SIZE, offset }),
  });

  const invalidate = () => qc.invalidateQueries({ queryKey: ["loans"] });

  const borrowMut = useMutation({
    mutationFn: (payload: LoanCreate) => api.borrow(payload),
    onSuccess: () => {
      invalidate();
      qc.invalidateQueries({ queryKey: ["books"] });
      setBorrowOpen(false);
      setFormError(null);
    },
    onError: (e: unknown) => setFormError(e instanceof ApiError ? e.message : "Borrow failed"),
  });

  const returnMut = useMutation({
    mutationFn: (loanId: number) => api.returnLoan(loanId),
    onSuccess: () => {
      invalidate();
      qc.invalidateQueries({ queryKey: ["books"] });
    },
    onError: (e: unknown) => {
      const msg = e instanceof ApiError ? e.message : "Return failed";
      toast(msg, "error");
    },
  });

  return (
    <div>
      <div className="mb-6 flex items-center justify-between">
        <h1 className="text-2xl font-bold text-gray-900">Loans</h1>
        <Button onClick={() => { setFormError(null); setBorrowOpen(true); }}>+ New loan</Button>
      </div>

      <div className="mb-4 flex gap-1 border-b border-gray-200">
        {TABS.map((t) => (
          <button
            key={t.id}
            onClick={() => { setTab(t.id); setOffset(0); }}
            className={`px-4 py-2 text-sm font-medium transition-colors ${
              tab === t.id
                ? "border-b-2 border-brand-600 text-brand-700"
                : "text-gray-500 hover:text-gray-800"
            }`}
          >
            {t.label}
          </button>
        ))}
      </div>

      {isLoading ? (
        <Loading />
      ) : isError ? (
        <ErrorBox message={error instanceof Error ? error.message : "Failed to load loans"} />
      ) : !data?.items.length ? (
        <EmptyState message="No loans in this view." />
      ) : (
        <>
        <Table>
          <THead>
            <TR>
              <TH>Book</TH>
              <TH>Member</TH>
              <TH>Borrowed</TH>
              <TH>Due</TH>
              <TH>Returned</TH>
              <TH>Status</TH>
              <TH className="text-right">Actions</TH>
            </TR>
          </THead>
          <TBody>
            {data.items.map((loan) => (
              <TR key={loan.id}>
                <TD className="font-medium">{loan.book?.title ?? `Book #${loan.book_id}`}</TD>
                <TD>{loan.member?.name ?? `Member #${loan.member_id}`}</TD>
                <TD className="text-gray-600">{formatDateTime(loan.borrowed_at)}</TD>
                <TD className="text-gray-600">{formatDateTime(loan.due_at)}</TD>
                <TD className="text-gray-600">{formatDateTime(loan.returned_at)}</TD>
                <TD>{statusBadge(loan)}</TD>
                <TD className="text-right">
                  {loan.status === "active" && (
                    <Button
                      variant="secondary"
                      onClick={() => returnMut.mutate(loan.id)}
                      disabled={returnMut.isPending}
                    >
                      Return
                    </Button>
                  )}
                </TD>
              </TR>
            ))}
          </TBody>
        </Table>
        <Pagination
          total={data.total}
          limit={PAGE_SIZE}
          offset={offset}
          onPageChange={setOffset}
        />
        </>
      )}

      <Modal open={borrowOpen} onClose={() => setBorrowOpen(false)} title="New loan">
        <BorrowForm
          onSubmit={async (values) => borrowMut.mutateAsync(values).then(() => undefined)}
          onCancel={() => setBorrowOpen(false)}
          submitting={borrowMut.isPending}
          error={formError}
        />
      </Modal>
    </div>
  );
}
