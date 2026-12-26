export const money = (value: number) =>
  new Intl.NumberFormat("en-IN", {
    style: "currency",
    currency: "INR",
    minimumFractionDigits: 0,
    maximumFractionDigits: 2,
  }).format(value / 100);
export class SessionExpired extends Error {}

export async function api(path: string, method = "GET", body?: unknown) {
  let r: Response;
  try {
    r = await fetch("/api/" + path, {
      method,
      headers:
        body instanceof FormData ? {} : { "Content-Type": "application/json" },
      body: body instanceof FormData ? body : JSON.stringify(body),
      signal: AbortSignal.timeout(30000),
    });
  } catch {
    throw new Error(
      "Couldn’t reach PaisaGuard. Check your connection and try again.",
    );
  }
  if (r.status === 401 && path !== "login") throw new SessionExpired();
  const result = await r.json().catch(() => null);
  if (!r.ok || !result) {
    const detail = result?.detail;
    const field = Array.isArray(detail) ? detail[0]?.loc?.at(-1) : null;
    throw new Error(
      typeof detail === "string"
        ? detail
        : field
          ? "Check the " + String(field).replaceAll("_", " ") + " field."
          : "PaisaGuard is temporarily unavailable. Please try again.",
    );
  }
  return result;
}
