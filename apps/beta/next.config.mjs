/** @type {import("next").NextConfig} */
const config = {
  poweredByHeader: false,
  experimental: { cpus: 1, webpackMemoryOptimizations: true },
  async headers() {
    return [{
      source: "/(.*)",
      headers: [
        {key:"X-Content-Type-Options", value:"nosniff"},
        {key:"Referrer-Policy", value:"strict-origin-when-cross-origin"},
        {key:"Content-Security-Policy", value:"frame-ancestors 'none'; base-uri 'self'; object-src 'none'; form-action 'self'"},
        {key:"Permissions-Policy", value:"camera=(), microphone=(), geolocation=()"},
      ],
    }];
  },
};
export default config;
