"use client";

import { FormEvent, useState } from "react";

import { Button } from "@/components/ui/button";
import { Input, Label } from "@/components/ui/input";
import type { Book, BookCreate } from "@/types/api";

type Props = {
  initial?: Book;
  onSubmit: (values: BookCreate) => Promise<void>;
  onCancel: () => void;
  submitting?: boolean;
  error?: string | null;
};

export function BookForm({ initial, onSubmit, onCancel, submitting, error }: Props) {
  const [title, setTitle] = useState(initial?.title ?? "");
  const [author, setAuthor] = useState(initial?.author ?? "");
  const [isbn, setIsbn] = useState(initial?.isbn ?? "");
  const [publishedYear, setPublishedYear] = useState<string>(
    initial?.published_year ? String(initial.published_year) : "",
  );
  const [totalCopies, setTotalCopies] = useState<string>(
    String(initial?.total_copies ?? 1),
  );

  const [validationError, setValidationError] = useState<string | null>(null);

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    const trimmedTitle = title.trim();
    const trimmedAuthor = author.trim();
    if (!trimmedTitle || !trimmedAuthor) {
      setValidationError("Title and author are required.");
      return;
    }
    const copies = Number(totalCopies);
    if (!Number.isFinite(copies) || copies < 0) {
      setValidationError("Total copies must be a non-negative number.");
      return;
    }
    setValidationError(null);
    await onSubmit({
      title: trimmedTitle,
      author: trimmedAuthor,
      isbn: isbn.trim() || null,
      published_year: publishedYear ? Number(publishedYear) : null,
      total_copies: copies,
    });
  };

  return (
    <form onSubmit={handleSubmit} className="space-y-4">
      <div>
        <Label htmlFor="title">Title</Label>
        <Input id="title" value={title} onChange={(e) => setTitle(e.target.value)} required />
      </div>
      <div>
        <Label htmlFor="author">Author</Label>
        <Input id="author" value={author} onChange={(e) => setAuthor(e.target.value)} required />
      </div>
      <div className="grid grid-cols-2 gap-3">
        <div>
          <Label htmlFor="isbn">ISBN</Label>
          <Input id="isbn" value={isbn ?? ""} onChange={(e) => setIsbn(e.target.value)} />
        </div>
        <div>
          <Label htmlFor="year">Published year</Label>
          <Input
            id="year"
            type="number"
            value={publishedYear}
            onChange={(e) => setPublishedYear(e.target.value)}
          />
        </div>
      </div>
      <div>
        <Label htmlFor="copies">Total copies</Label>
        <Input
          id="copies"
          type="number"
          min={0}
          value={totalCopies}
          onChange={(e) => setTotalCopies(e.target.value)}
          required
        />
      </div>
      {(validationError || error) && (
        <div className="text-sm text-red-600">{validationError || error}</div>
      )}
      <div className="flex justify-end gap-2">
        <Button type="button" variant="secondary" onClick={onCancel}>
          Cancel
        </Button>
        <Button type="submit" disabled={submitting}>
          {submitting ? "Saving…" : initial ? "Save" : "Create"}
        </Button>
      </div>
    </form>
  );
}
