"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import Link from "next/link";
import { useState } from "react";

import { MemberForm } from "@/components/members/member-form";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { EmptyState, ErrorBox, Loading } from "@/components/ui/empty";
import { Input } from "@/components/ui/input";
import { Modal } from "@/components/ui/modal";
import { Pagination } from "@/components/ui/pagination";
import { TBody, TD, TH, THead, TR, Table } from "@/components/ui/table";
import { ApiError, api } from "@/lib/api";
import { formatDate } from "@/lib/format";
import type { Member, MemberCreate, MemberStatus } from "@/types/api";

const PAGE_SIZE = 20;

const STATUS_VARIANT: Record<MemberStatus, "success" | "warning" | "default"> = {
  active: "success",
  suspended: "warning",
  inactive: "default",
};

export default function MembersPage() {
  const qc = useQueryClient();
  const [search, setSearch] = useState("");
  const [offset, setOffset] = useState(0);
  const [createOpen, setCreateOpen] = useState(false);
  const [editing, setEditing] = useState<Member | null>(null);
  const [formError, setFormError] = useState<string | null>(null);

  const { data, isLoading, isError, error } = useQuery({
    queryKey: ["members", { q: search, offset }],
    queryFn: () => api.listMembers({ q: search || undefined, limit: PAGE_SIZE, offset }),
  });

  const invalidate = () => qc.invalidateQueries({ queryKey: ["members"] });

  const createMut = useMutation({
    mutationFn: (payload: MemberCreate) => api.createMember(payload),
    onSuccess: () => {
      invalidate();
      setCreateOpen(false);
      setFormError(null);
    },
    onError: (e: unknown) => setFormError(e instanceof ApiError ? e.message : "Create failed"),
  });

  const updateMut = useMutation({
    mutationFn: ({ id, payload }: { id: number; payload: MemberCreate }) =>
      api.updateMember(id, payload),
    onSuccess: () => {
      invalidate();
      setEditing(null);
      setFormError(null);
    },
    onError: (e: unknown) => setFormError(e instanceof ApiError ? e.message : "Update failed"),
  });

  return (
    <div>
      <div className="mb-6 flex items-center justify-between">
        <h1 className="text-2xl font-bold text-gray-900">Members</h1>
        <Button onClick={() => { setFormError(null); setCreateOpen(true); }}>+ Add member</Button>
      </div>

      <div className="mb-4 max-w-sm">
        <Input
          placeholder="Search by name or email…"
          value={search}
          onChange={(e) => { setSearch(e.target.value); setOffset(0); }}
        />
      </div>

      {isLoading ? (
        <Loading />
      ) : isError ? (
        <ErrorBox message={error instanceof Error ? error.message : "Failed to load members"} />
      ) : !data?.items.length ? (
        <EmptyState message="No members yet. Add your first one above." />
      ) : (
        <>
        <Table>
          <THead>
            <TR>
              <TH>Name</TH>
              <TH>Email</TH>
              <TH>Phone</TH>
              <TH>Member since</TH>
              <TH>Status</TH>
              <TH className="text-right">Actions</TH>
            </TR>
          </THead>
          <TBody>
            {data.items.map((member) => (
              <TR key={member.id}>
                <TD className="font-medium">
                  <Link href={`/members/${member.id}`} className="text-brand-600 hover:underline">
                    {member.name}
                  </Link>
                </TD>
                <TD>{member.email}</TD>
                <TD className="text-gray-500">{member.phone ?? "—"}</TD>
                <TD className="text-gray-500">{formatDate(member.membership_date)}</TD>
                <TD>
                  <Badge variant={STATUS_VARIANT[member.status]}>{member.status}</Badge>
                </TD>
                <TD className="text-right">
                  <Button variant="secondary" onClick={() => { setFormError(null); setEditing(member); }}>
                    Edit
                  </Button>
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

      <Modal open={createOpen} onClose={() => setCreateOpen(false)} title="Add member">
        <MemberForm
          onSubmit={async (values) => createMut.mutateAsync(values).then(() => undefined)}
          onCancel={() => setCreateOpen(false)}
          submitting={createMut.isPending}
          error={formError}
        />
      </Modal>

      <Modal open={!!editing} onClose={() => setEditing(null)} title="Edit member">
        {editing && (
          <MemberForm
            initial={editing}
            onSubmit={async (values) =>
              updateMut.mutateAsync({ id: editing.id, payload: values }).then(() => undefined)
            }
            onCancel={() => setEditing(null)}
            submitting={updateMut.isPending}
            error={formError}
          />
        )}
      </Modal>
    </div>
  );
}
