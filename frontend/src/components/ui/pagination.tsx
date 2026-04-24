"use client";

import { Button } from "@/components/ui/button";

type Props = {
  total: number;
  limit: number;
  offset: number;
  onPageChange: (newOffset: number) => void;
};

export function Pagination({ total, limit, offset, onPageChange }: Props) {
  if (total <= limit) return null;

  const currentPage = Math.floor(offset / limit) + 1;
  const totalPages = Math.ceil(total / limit);

  return (
    <div className="mt-4 flex items-center justify-between border-t border-gray-200 pt-4">
      <p className="text-sm text-gray-600">
        Showing {offset + 1}–{Math.min(offset + limit, total)} of {total}
      </p>
      <div className="flex gap-2">
        <Button
          variant="secondary"
          disabled={currentPage <= 1}
          onClick={() => onPageChange(offset - limit)}
        >
          Previous
        </Button>
        <span className="flex items-center px-2 text-sm text-gray-600">
          Page {currentPage} of {totalPages}
        </span>
        <Button
          variant="secondary"
          disabled={currentPage >= totalPages}
          onClick={() => onPageChange(offset + limit)}
        >
          Next
        </Button>
      </div>
    </div>
  );
}
