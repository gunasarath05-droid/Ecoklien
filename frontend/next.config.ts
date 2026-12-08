import type { NextConfig } from "next";
import { Base_Url } from "./src/components/BaseUrl.js";

// Images uploaded in the Django admin are served by the backend (Base_Url/media/...).
const backend = new URL(Base_Url);

const nextConfig: NextConfig = {
  // Self-contained build (.next/standalone/server.js): built in GitHub Actions and copied to the VPS
  // as a release folder, so the live site keeps running while a new version is built.
  output: "standalone",
  turbopack: {
    rules: {
      "*.css": {
        loaders: ["@tailwindcss/turbopack"],
        as: "*.css",
      },
    },
  },
  images: {
    // Only for local development against a backend on this machine; never with a public backend.
    dangerouslyAllowLocalIP: ["localhost", "127.0.0.1"].includes(backend.hostname),
    remotePatterns: [
      {
        protocol: backend.protocol.replace(":", "") as "http" | "https",
        hostname: backend.hostname,
        port: backend.port,
        pathname: "/media/**",
      },
      // YouTube thumbnails for videos added in the admin without their own thumbnail.
      { protocol: "https", hostname: "i.ytimg.com", pathname: "/vi/**" },
    ],
  },
};

export default nextConfig;
