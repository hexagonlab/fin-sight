/** @type {import('next').NextConfig} */
const nextConfig = {
  experimental: {
    serverActions: {
      allowedOrigins: ["myscore.mn", "*.myscore.mn"],
    },
  },
};

module.exports = nextConfig;
