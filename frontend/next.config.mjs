const config = {
  devIndicators: false,
  async rewrites() {
    return [
      {
        source: "/api/:path*",
        destination:
          (process.env.API_ORIGIN || "http://127.0.0.1:18123") + "/api/:path*",
      },
    ];
  },
};
export default config;
