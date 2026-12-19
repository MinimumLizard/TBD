// The response headers every page and API answer carries (next.config.ts). Pure, so it can be tested.
//
// The policy allows only this site's own scripts, styles, pictures and fonts: the site loads nothing from anywhere
// else. Inline scripts and styles are still allowed, because Next.js writes its page data as inline scripts and the
// charts use inline styles; tightening that needs a per-request nonce (Next.js's "strict CSP" guide), a later step.
// Even so, the policy stops a page from loading a script from another site, sending data to another site, being
// framed, or having its links re-pointed by an injected <base> tag.
export function contentSecurityPolicy(dev = false): string {
  return [
    "default-src 'self'",
    `script-src 'self' 'unsafe-inline'${dev ? " 'unsafe-eval'" : ""}`, // React uses eval only in development
    "style-src 'self' 'unsafe-inline'",
    "img-src 'self' data: blob:",
    "font-src 'self' data:",
    `connect-src 'self'${dev ? " ws: wss:" : ""}`, // the development server's live reload
    "object-src 'none'",
    "base-uri 'self'",
    "form-action 'self'",
    "frame-ancestors 'none'",
  ].join("; ");
}

export function securityHeaders(dev = false): { key: string; value: string }[] {
  return [
    { key: "Content-Security-Policy", value: contentSecurityPolicy(dev) },
    { key: "X-Content-Type-Options", value: "nosniff" },
    { key: "Referrer-Policy", value: "strict-origin-when-cross-origin" },
    { key: "X-Frame-Options", value: "DENY" }, // older browsers; frame-ancestors above for the rest
    // HTTPS only, for two years. Not includeSubDomains: other subdomains of the owner's domain are not this site's.
    { key: "Strict-Transport-Security", value: "max-age=63072000" },
    { key: "Permissions-Policy", value: "camera=(), microphone=(), geolocation=(), payment=(), usb=(), browsing-topics=()" },
    { key: "Cross-Origin-Opener-Policy", value: "same-origin" },
  ];
}
