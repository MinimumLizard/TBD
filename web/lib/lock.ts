// An optional password over the whole site, for a private soft launch (owner, 2026-11-26): set SITE_PASSWORD on the
// host and every page and API asks for it (the browser's own sign-in box: HTTP Basic, over HTTPS); leave it unset and
// the site is open. Any user name is accepted; only the password is checked. Pure, so it can be tested.

/** True when a password is set and the request's Authorization header does not carry it. */
export function locked(authorization: string | null | undefined, password: string | undefined): boolean {
  if (!password) return false;
  const match = /^Basic\s+([A-Za-z0-9+/=]+)$/i.exec(authorization ?? "");
  if (!match) return true;
  let decoded: string;
  try {
    decoded = atob(match[1]);
  } catch {
    return true;
  }
  if (decoded.indexOf(":") < 0) return true;
  const given = decoded.slice(decoded.indexOf(":") + 1);
  // atob gives the UTF-8 bytes as characters, so compare against the password's bytes too (a password with é or
  // Sinhala letters would otherwise never match).
  const expected = Array.from(new TextEncoder().encode(password), (b) => String.fromCharCode(b)).join("");
  // Compare every position of the longer of the two, so the time taken says nothing about how much was right, not
  // even the password's length.
  let diff = given.length ^ expected.length;
  for (let i = 0; i < Math.max(given.length, expected.length); i++) {
    diff |= (given.charCodeAt(i) || 0) ^ (expected.charCodeAt(i) || 0);
  }
  return diff !== 0;
}

export const LOCK_HEADERS: Record<string, string> = {
  "WWW-Authenticate": 'Basic realm="ZinvestIQ preview", charset="UTF-8"',
  "Cache-Control": "no-store",
  "X-Robots-Tag": "noindex, nofollow",
};
