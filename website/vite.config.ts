import { defineConfig, type Plugin } from "vite";

// SITE_BASE: path the host serves the site under. SITE_URL: public address for og:image and the
// canonical link; set it again if the host gives a different address.
const SITE_URL = new URL(process.env.SITE_URL ?? "https://harsh-zero-label-calibration-study.dhruv249983.chatgpt.site/").href.replace(/\/?$/, "/");

function siteUrl(): Plugin {
  return {
    name: "site-url",
    generateBundle() { this.emitFile({ type: "asset", fileName: "robots.txt", source: "User-agent: *\nDisallow: /\n" }); },
    transformIndexHtml: {
      order: "post",
      handler(html, ctx) {
        let out = html.replace(/(<meta property="og:image" content=")\.\/share\.png(")/, `$1${SITE_URL}share.png$2`);
        if (ctx.filename.endsWith("/index.html")) out = out.replace("</title>", `</title>\n  <link rel="canonical" href="${SITE_URL}">`);
        return out;
      },
    },
  };
}

export default defineConfig({
  base: process.env.SITE_BASE ?? "/",
  plugins: [siteUrl()],
  build: { outDir: "dist", emptyOutDir: true, assetsInlineLimit: 0, rollupOptions: { input: { main: "index.html", notfound: "404.html" } } },
});
