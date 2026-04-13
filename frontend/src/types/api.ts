export type Page<T> = {
  items: T[];
  total: number;
  limit: number;
  offset: number;
};

export type Book = {
  id: number;
  title: string;
  author: string;
  isbn: string | null;
  published_year: number | null;
  total_copies: number;
  available_copies: number;
  created_at: string;
  updated_at: string;
};

export type BookCreate = {
  title: string;
  author: string;
  isbn?: string | null;
  published_year?: number | null;
  total_copies: number;
};

export type BookUpdate = Partial<BookCreate>;

export type MemberStatus = "active" | "suspended" | "inactive";

export type Member = {
  id: number;
  name: string;
  email: string;
  phone: string | null;
  status: MemberStatus;
  membership_date: string;
  created_at: string;
  updated_at: string;
};

export type MemberCreate = {
  name: string;
  email: string;
  phone?: string | null;
  status?: MemberStatus;
};

export type MemberUpdate = Partial<MemberCreate>;

export type LoanStatus = "active" | "returned";

export type Loan = {
  id: number;
  book_id: number;
  member_id: number;
  borrowed_at: string;
  due_at: string;
  returned_at: string | null;
  status: LoanStatus;
  created_at: string;
  is_overdue: boolean;
  book?: Book | null;
  member?: Member | null;
};

export type LoanCreate = {
  book_id: number;
  member_id: number;
  due_at?: string;
};

export type ApiErrorBody = {
  detail:
    | string
    | { code: string; message: string }
    | Array<{ loc: (string | number)[]; msg: string; type: string }>;
};
