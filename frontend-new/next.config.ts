import type { NextConfig } from "next";

const isDev = process.env.NODE_ENV === 'development';

const nextConfig: NextConfig = {
  // 生产构建使用静态导出 + basePath，开发模式不加
  ...(isDev ? {} : {
    output: 'export' as const,
    basePath: '/rag',
    trailingSlash: true,
  }),
  images: {
    unoptimized: true,
  },
};

export default nextConfig;
