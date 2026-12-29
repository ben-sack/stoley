/** @type {import('next').NextConfig} */
const nextConfig = {
  reactStrictMode: true,
  // file names carry no version, so: use the kept copy at once for a day, and look for a new one behind it for a week
  async headers() {
    return ['/site/:path+', '/after-hours/books/:path+', '/after-hours/posters/:path+'].map((source) => ({ source, headers: [{ key: 'Cache-Control', value: 'public, max-age=86400, stale-while-revalidate=604800' }] }))
  },
  // addresses that were shared while this was a prototype
  async redirects() {
    return [
      { source: '/proto-a', destination: '/', permanent: false },
      { source: '/proto-a/:path+', destination: '/site/:path+', permanent: false },
      { source: '/after-hours/lab', has: [{ type: 'query', key: 'move', value: 'free' }], destination: '/room', permanent: false },
    ]
  },
  images: {
    unoptimized: true,
  },
}

module.exports = nextConfig
