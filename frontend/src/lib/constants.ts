/**
 * Centralized API configuration and endpoint paths.
 */

export const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000/api/v1";

export const ENDPOINTS = {
  // Books
  books: "/books",
  book: (id: number) => `/books/${id}`,

  // Members
  members: "/members",
  member: (id: number) => `/members/${id}`,
  memberLoans: (id: number) => `/members/${id}/loans`,

  // Loans
  loans: "/loans",
  loan: (id: number) => `/loans/${id}`,
  returnLoan: (id: number) => `/loans/${id}/return`,
} as const;
