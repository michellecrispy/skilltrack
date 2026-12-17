/** Accept only same-app paths such as "/skills?q=x"; reject "//host", "/\\host" and URLs. */
export function safeRedirectPath(candidate: unknown, fallback = "/dashboard"): string {
  if (typeof candidate !== "string") return fallback;
  if (!candidate.startsWith("/") || candidate.startsWith("//") || candidate.startsWith("/\\")) {
    return fallback;
  }
  if (candidate === "/login" || candidate === "/register") return fallback;
  return candidate;
}
