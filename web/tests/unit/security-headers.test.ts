import { describe, expect, test } from "vitest";

import { contentSecurityPolicy, securityHeaders } from "@/lib/security-headers";

describe("security headers", () => {
  test("the policy keeps scripts, connections and frames to this site", () => {
    const csp = contentSecurityPolicy();
    expect(csp).toContain("default-src 'self'");
    expect(csp).toContain("object-src 'none'");
    expect(csp).toContain("frame-ancestors 'none'");
    expect(csp).toContain("base-uri 'self'");
    expect(csp).toContain("form-action 'self'");
    expect(csp).toContain("connect-src 'self'");
    expect(csp).not.toMatch(/https?:|\*/); // no other site is allowed anywhere
    expect(csp).not.toContain("unsafe-eval"); // production never needs eval
  });

  test("development adds only what React's debugging and live reload need", () => {
    const dev = contentSecurityPolicy(true);
    expect(dev).toContain("'unsafe-eval'");
    expect(dev).toContain("ws:");
  });

  test("every answer carries HTTPS-only, no framing and no device permissions", () => {
    const h = Object.fromEntries(securityHeaders().map(({ key, value }) => [key, value]));
    expect(h["Strict-Transport-Security"]).toMatch(/max-age=\d{8}/);
    expect(h["X-Frame-Options"]).toBe("DENY");
    expect(h["Permissions-Policy"]).toContain("camera=()");
    expect(h["X-Content-Type-Options"]).toBe("nosniff");
  });
});
