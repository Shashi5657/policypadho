import type { NextConfig } from "next";

const API_URL = process.env.API_URL ?? "http://127.0.0.1:8000";

const SECURITY_HEADERS = [
  { key: "X-Frame-Options", value: "DENY" }, // no other site can show this one inside itself
  { key: "X-Content-Type-Options", value: "nosniff" },
  { key: "Referrer-Policy", value: "strict-origin-when-cross-origin" },
];

const nextConfig: NextConfig = {
  output: process.env.VERCEL ? undefined : "standalone", // a small server for Docker
  poweredByHeader: false,
  async headers() {
    return [{ source: "/:path*", headers: SECURITY_HEADERS }];
  },
  // The browser only talks to this site; /api/* is passed on to the Python backend.
  async rewrites() {
    return [{ source: "/api/:path*", destination: `${API_URL}/:path*` }];
  },
  experimental: {
    // Reading a long upload or waiting for the AI can take longer than the default 30 seconds.
    proxyTimeout: 120_000,
  },
  turbopack: {
    rules: {
      "*.css": { loaders: ["@tailwindcss/turbopack"], as: "*.css" },
    },
  },
};

export default nextConfig;
