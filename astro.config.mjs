import { defineConfig } from "astro/config";
import sitemap from "@astrojs/sitemap";
import { copyFile } from "node:fs/promises";
import { fileURLToPath } from "node:url";

// The public sitemap URL is /sitemap.xml. GitHub Pages cannot 301 it to the index
// @astrojs/sitemap writes, so publish a copy of the generated index under that name.
const sitemapAlias = {
  name: "sitemap-alias",
  hooks: {
    "astro:build:done": async ({ dir }) => {
      const out = fileURLToPath(dir);
      await copyFile(`${out}sitemap-index.xml`, `${out}sitemap.xml`);
    },
  },
};

export default defineConfig({
  site: process.env.SITE_URL || "https://stats.euiyun.com",
  base: process.env.BASE_PATH || "/",
  trailingSlash: "always",
  outDir: process.env.OUT_DIR || "./dist",
  cacheDir: process.env.CACHE_DIR || "./node_modules/.astro",
  build: { format: "directory" },
  integrations: [sitemap(), sitemapAlias],
});
