import type {
  ApiErrorBody,
  Book,
  BookCreate,
  BookUpdate,
  Loan,
  LoanCreate,
  LoanStatus,
  Member,
  MemberCreate,
  MemberStatus,
  MemberUpdate,
  Page,
} from "@/types/api";

const BASE_URL =
  process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000/api/v1";

export class ApiError extends Error {
  status: number;
  code?: string;
  body?: ApiErrorBody;

  constructor(message: string, status: number, body?: ApiErrorBody, code?: string) {
    super(message);
    this.status = status;
    this.body = body;
    this.code = code;
  }
}

function extractMessage(body: ApiErrorBody | undefined, fallback: string): {
  message: string;
  code?: string;
} {
  if (!body) return { message: fallback };
  const d = body.detail;
  if (typeof d === "string") return { message: d };
  if (Array.isArray(d)) {
    return { message: d.map((e) => `${e.loc.join(".")}: ${e.msg}`).join("; ") };
  }
  if (d && typeof d === "object" && "message" in d) {
    return { message: d.message, code: d.code };
  }
  return { message: fallback };
}

async function request<T>(
  path: string,
  init: RequestInit = {},
): Promise<T> {
  const res = await fetch(`${BASE_URL}${path}`, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...(init.headers ?? {}),
    },
    cache: "no-store",
  });

  if (!res.ok) {
    let body: ApiErrorBody | undefined;
    try {
      body = await res.json();
    } catch {
      // body not JSON
    }
    const { message, code } = extractMessage(body, `HTTP ${res.status}`);
    throw new ApiError(message, res.status, body, code);
  }

  if (res.status === 204) return undefined as T;
  return (await res.json()) as T;
}

function qs(params: Record<string, unknown>): string {
  const entries = Object.entries(params).filter(
    ([, v]) => v !== undefined && v !== null && v !== "",
  );
  if (entries.length === 0) return "";
  const sp = new URLSearchParams();
  for (const [k, v] of entries) sp.set(k, String(v));
  return `?${sp.toString()}`;
}

export const api = {
  // Books
  listBooks: (params: { q?: string; author?: string; available_only?: boolean; limit?: number; offset?: number } = {}) =>
    request<Page<Book>>(`/books${qs(params)}`),
  getBook: (id: number) => request<Book>(`/books/${id}`),
  createBook: (payload: BookCreate) =>
    request<Book>("/books", { method: "POST", body: JSON.stringify(payload) }),
  updateBook: (id: number, payload: BookUpdate) =>
    request<Book>(`/books/${id}`, { method: "PATCH", body: JSON.stringify(payload) }),
  deleteBook: (id: number) => request<void>(`/books/${id}`, { method: "DELETE" }),

  // Members
  listMembers: (params: { q?: string; status?: MemberStatus; limit?: number; offset?: number } = {}) =>
    request<Page<Member>>(`/members${qs(params)}`),
  getMember: (id: number) => request<Member>(`/members/${id}`),
  createMember: (payload: MemberCreate) =>
    request<Member>("/members", { method: "POST", body: JSON.stringify(payload) }),
  updateMember: (id: number, payload: MemberUpdate) =>
    request<Member>(`/members/${id}`, { method: "PATCH", body: JSON.stringify(payload) }),
  listMemberLoans: (id: number, params: { status?: LoanStatus; limit?: number; offset?: number } = {}) =>
    request<Page<Loan>>(`/members/${id}/loans${qs(params)}`),

  // Loans
  listLoans: (params: { member_id?: number; book_id?: number; status?: LoanStatus; overdue?: boolean; limit?: number; offset?: number } = {}) =>
    request<Page<Loan>>(`/loans${qs(params)}`),
  getLoan: (id: number) => request<Loan>(`/loans/${id}`),
  borrow: (payload: LoanCreate) =>
    request<Loan>("/loans", { method: "POST", body: JSON.stringify(payload) }),
  returnLoan: (id: number) =>
    request<Loan>(`/loans/${id}/return`, { method: "PATCH" }),
};
