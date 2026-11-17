
const API_BASE_URL = (
  import.meta.env.VITE_API_BASE_URL || "http://localhost:8000"
).replace(/\/$/, "");

export class ApiError extends Error {
  public readonly status: number;
  public readonly requestId?: string;

  constructor(message: string, status: number, requestId?: string) {
    super(message);

    this.name = "ApiError";
    this.status = status;
    this.requestId = requestId;
  }
}

export async function apiRequest<T>(path: string, options: RequestInit = {}): Promise<T> {
  let response: Response;

  try {
    response = await fetch(`${API_BASE_URL}${path}`, options);
  } catch {
    throw new ApiError(
      "Cannot connect to server, please check your connection",
      0,
    );
  }

  const requestId = response.headers.get("X-Request-ID");

  if (!response.ok) {
    let message = `Request failed with status ${response.status}.`;

    try {
      const body = await response.json();

      if (typeof body.detail === "string") {
        message = body.detail;
      } else if (Array.isArray(body.detail)) {
        message = body.detail
          .map((item: { msg?: string }) => item.msg || "Invalid request")
          .join(", ");
      }
    } catch {
      // Keep the default error message if the response isn't JSON.
    }

    throw new ApiError(message, response.status, requestId ?? undefined);
  }

  if (response.status === 204) {
    return undefined as T;
  }

  return response.json() as Promise<T>;
}
