import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  output: 'export',
  basePath: '/rag',
  images: {
    unoptimized: true,
  },
  trailingSlash: true,
};

export default nextConfig;
