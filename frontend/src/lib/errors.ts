export interface ErrorIssue {
  field: string;
  message: string;
  type: string;
}

export class ApiError extends Error {
  readonly status: number;
  readonly code: string;
  readonly details: Record<string, unknown>;
  readonly requestId: string | null;

  constructor(options: {
    status: number;
    code: string;
    message: string;
    details?: Record<string, unknown>;
    requestId?: string | null;
  }) {
    super(options.message);
    this.name = 'ApiError';
    this.status = options.status;
    this.code = options.code;
    this.details = options.details ?? {};
    this.requestId = options.requestId ?? null;
  }
}

export function extractErrorMessage(err: unknown): { message: string; requestId: string | null } {
  if (err instanceof ApiError) {
    return { message: err.message, requestId: err.requestId };
  }
  if (err instanceof Error && err.message) {
    return { message: err.message, requestId: null };
  }
  return { message: 'Unable to reach the local SANKALPA API.', requestId: null };
}
