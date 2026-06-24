/** @type {import('next').NextConfig} */
const nextConfig = {
  images: { unoptimized: true, remotePatterns: [{ protocol: 'https', hostname: 'image.pollinations.ai' }] },
  ...(process.env.DOCKER_BUILD === '1' ? { output: 'standalone' } : {}),
}

module.exports = nextConfig
