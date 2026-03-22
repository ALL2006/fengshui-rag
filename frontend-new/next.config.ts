import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  output: 'export',
  basePath: '/rag',
  images: {
    unoptimized: true,
  },
  trailingSlash: true,
  // 显式定义 generateBuildId 修复 Next.js 15.2.4 的 bug
  generateBuildId: async () => {
    return 'build-' + Date.now();
  },
};

export default nextConfig;
