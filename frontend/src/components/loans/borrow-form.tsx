"use client";

import { useQuery } from "@tanstack/react-query";
import { FormEvent, useState } from "react";

import { Button } from "@/components/ui/button";
import { Label, Select } from "@/components/ui/input";
import { api } from "@/lib/api";
import type { LoanCreate } from "@/types/api";

type Props = {
  onSubmit: (values: LoanCreate) => Promise<void>;
  onCancel: () => void;
  submitting?: boolean;
  error?: string | null;
};

export function BorrowForm({ onSubmit, onCancel, submitting, error }: Props) {
  const [bookId, setBookId] = useState<string>("");
  const [memberId, setMemberId] = useState<string>("");

  const books = useQuery({
    queryKey: ["books", { available_only: true, limit: 200 }],
    queryFn: () => api.listBooks({ available_only: true, limit: 200 }),
  });
  const members = useQuery({
    queryKey: ["members", { status: "active", limit: 200 }],
    queryFn: () => api.listMembers({ status: "active", limit: 200 }),
  });

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    if (!bookId || !memberId) return;
    await onSubmit({ book_id: Number(bookId), member_id: Number(memberId) });
  };

  return (
    <form onSubmit={handleSubmit} className="space-y-4">
      <div>
        <Label htmlFor="book">Book</Label>
        <Select id="book" value={bookId} onChange={(e) => setBookId(e.target.value)} required>
          <option value="">— Select a book —</option>
          {books.data?.items.map((b) => (
            <option key={b.id} value={b.id}>
              {b.title} ({b.available_copies}/{b.total_copies} available)
            </option>
          ))}
        </Select>
        {books.data && books.data.items.length === 0 && (
          <div className="mt-1 text-xs text-amber-600">No books with available copies.</div>
        )}
      </div>
      <div>
        <Label htmlFor="member">Member</Label>
        <Select
          id="member"
          value={memberId}
          onChange={(e) => setMemberId(e.target.value)}
          required
        >
          <option value="">— Select a member —</option>
          {members.data?.items.map((m) => (
            <option key={m.id} value={m.id}>
              {m.name} ({m.email})
            </option>
          ))}
        </Select>
      </div>
      {error && <div className="text-sm text-red-600">{error}</div>}
      <div className="flex justify-end gap-2">
        <Button type="button" variant="secondary" onClick={onCancel}>
          Cancel
        </Button>
        <Button type="submit" disabled={submitting || !bookId || !memberId}>
          {submitting ? "Borrowing…" : "Borrow"}
        </Button>
      </div>
    </form>
  );
}
