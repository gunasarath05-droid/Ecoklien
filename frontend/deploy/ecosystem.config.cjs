// pm2 config for the live website, used by .github/workflows/deploy-frontend.yml.
// Each deploy is a folder releases/<commit>; "current" points at the live one.
// Two instances in cluster mode: `pm2 reload` replaces them one at a time, so the site never goes down.
module.exports = {
  apps: [
    {
      name: "landing",
      cwd: `${process.env.HOME}/htdocs/landingpage.ecoklien.com/current`,
      script: "server.js",
      instances: 2,
      exec_mode: "cluster",
      max_memory_restart: "400M",
      env: {
        NODE_ENV: "production",
        HOSTNAME: "127.0.0.1",
        PORT: process.env.LANDING_PORT || "3000",
      },
    },
  ],
};
