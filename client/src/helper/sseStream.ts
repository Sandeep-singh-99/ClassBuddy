const VITE_API_URL = import.meta.env.VITE_API_BASE_URL || "http://localhost:8000/api/v1";
const CLIENT_ID = import.meta.env.VITE_OAUTH_CLIENT_ID || "classbuddy-web";

export interface SSEEventData {
  chunk?: string;
  note_id?: string;
  done?: boolean;
  reset?: boolean;
  error?: string;
  [key: string]: unknown;
}

export interface FetchSSEOptions {
  url: string;
  method?: "GET" | "POST";
  headers?: Record<string, string>;
  body?: BodyInit | Record<string, unknown> | null;
  signal?: AbortSignal;
  onChunk: (data: SSEEventData) => void;
  onDone?: () => void;
  onError?: (error: Error) => void;
}

async function refreshAuthCookie(signal?: AbortSignal): Promise<boolean> {
  try {
    const params = new URLSearchParams();
    params.append("grant_type", "refresh_token");
    params.append("client_id", CLIENT_ID);
    const res = await fetch(`${VITE_API_URL}/oauth/token`, {
      method: "POST",
      headers: { "Content-Type": "application/x-www-form-urlencoded" },
      body: params,
      credentials: "include",
      signal,
    });
    if (!res.ok) {
      window.dispatchEvent(new CustomEvent("auth:session-expired"));
      return false;
    }
    return true;
  } catch {
    return false;
  }
}

/**
 * Robust SSE Stream Reader that buffers chunk streams, handles TCP fragmentation,
 * normalizes CRLF boundaries, and transparently refreshes expired HttpOnly cookies on 401.
 */
export async function fetchSSEStream({
  url,
  method = "POST",
  headers = {},
  body,
  signal,
  onChunk,
  onDone,
  onError,
}: FetchSSEOptions): Promise<void> {
  try {
    const isFormData = body instanceof URLSearchParams || body instanceof FormData;

    const requestHeaders: Record<string, string> = {
      ...headers,
    };

    if (!isFormData && body && typeof body === "object" && !requestHeaders["Content-Type"]) {
      requestHeaders["Content-Type"] = "application/json";
    }

    const requestInit: RequestInit = {
      method,
      headers: requestHeaders,
      body: isFormData
        ? body
        : body
          ? typeof body === "string"
            ? body
            : JSON.stringify(body)
          : undefined,
      credentials: "include",
      signal,
    };

    let response = await fetch(url, requestInit);

    if (response.status === 401) {
      const refreshed = await refreshAuthCookie(signal);
      if (refreshed) {
        response = await fetch(url, requestInit);
      }
    }

    if (!response.ok) {
      const errorText = await response.text().catch(() => response.statusText);
      throw new Error(`HTTP error ${response.status}: ${errorText}`);
    }

    if (!response.body) {
      throw new Error("Response body is null or streaming is not supported.");
    }

    const reader = response.body.getReader();
    const decoder = new TextDecoder("utf-8");
    let buffer = "";

    const processDataLine = async (dataStr: string): Promise<"done" | "continue"> => {
      let data: SSEEventData;
      try {
        data = JSON.parse(dataStr) as SSEEventData;
      } catch (err) {
        console.error("Error parsing SSE JSON chunk:", err, "Raw data:", dataStr);
        return "continue";
      }

      if (data.error) {
        const err = new Error(data.error);
        await reader.cancel().catch(() => {});
        if (onError) {
          onError(err);
          return "done";
        }
        throw err;
      }

      onChunk(data);
      if (data.done) {
        if (onDone) onDone();
        return "done";
      }
      return "continue";
    };

    while (true) {
      const { value, done } = await reader.read();
      if (done) break;

      buffer += decoder.decode(value, { stream: true });

      // Split buffer by double newline (supports both LF and CRLF)
      const parts = buffer.split(/\r?\n\r?\n/);
      buffer = parts.pop() || "";

      for (const eventBlock of parts) {
        const lines = eventBlock.split(/\r?\n/);
        for (const line of lines) {
          const trimmed = line.trim();
          if (trimmed.startsWith("data: ")) {
            const dataStr = trimmed.slice(6).trim();
            if (!dataStr) continue;
            const status = await processDataLine(dataStr);
            if (status === "done") return;
          }
        }
      }
    }

    // Flush remainder if any
    const remaining = buffer.trim();
    if (remaining.startsWith("data: ")) {
      const dataStr = remaining.slice(6).trim();
      if (dataStr) {
        const status = await processDataLine(dataStr);
        if (status === "done") return;
      }
    }

    if (onDone) onDone();
  } catch (err: unknown) {
    if (err instanceof Error && err.name === "AbortError") {
      return;
    }
    const errorObj = err instanceof Error ? err : new Error(String(err));
    if (onError) {
      onError(errorObj);
    } else {
      throw errorObj;
    }
  }
}
