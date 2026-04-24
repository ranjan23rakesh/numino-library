"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";

import { BookForm } from "@/components/books/book-form";
import { Button } from "@/components/ui/button";
import { EmptyState, ErrorBox, Loading } from "@/components/ui/empty";
import { Input } from "@/components/ui/input";
import { Modal } from "@/components/ui/modal";
import { Pagination } from "@/components/ui/pagination";
import { TBody, TD, TH, THead, TR, Table } from "@/components/ui/table";
import { useToast } from "@/components/ui/toast";
import { ApiError, api } from "@/lib/api";
import type { Book, BookCreate } from "@/types/api";

const PAGE_SIZE = 20;

export default function BooksPage() {
  const qc = useQueryClient();
  const { toast } = useToast();
  const [search, setSearch] = useState("");
  const [offset, setOffset] = useState(0);
  const [createOpen, setCreateOpen] = useState(false);
  const [editing, setEditing] = useState<Book | null>(null);
  const [formError, setFormError] = useState<string | null>(null);

  const { data, isLoading, isError, error } = useQuery({
    queryKey: ["books", { q: search, offset }],
    queryFn: () => api.listBooks({ q: search || undefined, limit: PAGE_SIZE, offset }),
  });

  const invalidate = () => qc.invalidateQueries({ queryKey: ["books"] });

  const createMut = useMutation({
    mutationFn: (payload: BookCreate) => api.createBook(payload),
    onSuccess: () => {
      invalidate();
      setCreateOpen(false);
      setFormError(null);
    },
    onError: (e: unknown) => setFormError(e instanceof ApiError ? e.message : "Create failed"),
  });

  const updateMut = useMutation({
    mutationFn: ({ id, payload }: { id: number; payload: BookCreate }) =>
      api.updateBook(id, payload),
    onSuccess: () => {
      invalidate();
      setEditing(null);
      setFormError(null);
    },
    onError: (e: unknown) => setFormError(e instanceof ApiError ? e.message : "Update failed"),
  });

  const deleteMut = useMutation({
    mutationFn: (id: number) => api.deleteBook(id),
    onSuccess: invalidate,
    onError: (e: unknown) => {
      const msg = e instanceof ApiError ? e.message : "Delete failed";
      toast(msg, "error");
    },
  });

  const handleDelete = (book: Book) => {
    if (window.confirm(`Delete "${book.title}"?`)) {
      deleteMut.mutate(book.id);
    }
  };

  return (
    <div>
      <div className="mb-6 flex items-center justify-between">
        <h1 className="text-2xl font-bold text-gray-900">Books</h1>
        <Button onClick={() => { setFormError(null); setCreateOpen(true); }}>+ Add book</Button>
      </div>

      <div className="mb-4 max-w-sm">
        <Input
          placeholder="Search by title, author, or ISBN…"
          value={search}
          onChange={(e) => { setSearch(e.target.value); setOffset(0); }}
        />
      </div>

      {isLoading ? (
        <Loading />
      ) : isError ? (
        <ErrorBox message={error instanceof Error ? error.message : "Failed to load books"} />
      ) : !data?.items.length ? (
        <EmptyState message="No books yet. Add your first one above." />
      ) : (
        <>
        <Table>
          <THead>
            <TR>
              <TH>Title</TH>
              <TH>Author</TH>
              <TH>ISBN</TH>
              <TH>Year</TH>
              <TH>Available / Total</TH>
              <TH className="text-right">Actions</TH>
            </TR>
          </THead>
          <TBody>
            {data.items.map((book) => (
              <TR key={book.id}>
                <TD className="font-medium">{book.title}</TD>
                <TD>{book.author}</TD>
                <TD className="text-gray-500">{book.isbn ?? "—"}</TD>
                <TD className="text-gray-500">{book.published_year ?? "—"}</TD>
                <TD>
                  <span
                    className={
                      book.available_copies === 0
                        ? "font-medium text-red-600"
                        : "text-gray-800"
                    }
                  >
                    {book.available_copies} / {book.total_copies}
                  </span>
                </TD>
                <TD className="text-right">
                  <div className="flex justify-end gap-2">
                    <Button variant="secondary" onClick={() => { setFormError(null); setEditing(book); }}>
                      Edit
                    </Button>
                    <Button variant="danger" onClick={() => handleDelete(book)}>
                      Delete
                    </Button>
                  </div>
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

      <Modal open={createOpen} onClose={() => setCreateOpen(false)} title="Add book">
        <BookForm
          onSubmit={async (values) => createMut.mutateAsync(values).then(() => undefined)}
          onCancel={() => setCreateOpen(false)}
          submitting={createMut.isPending}
          error={formError}
        />
      </Modal>

      <Modal open={!!editing} onClose={() => setEditing(null)} title="Edit book">
        {editing && (
          <BookForm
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
