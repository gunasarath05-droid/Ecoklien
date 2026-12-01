#!/usr/bin/env node
/**
 * Export the website's built-in Media content (English + translations) from the Next.js
 * frontend's TypeScript data files to JSON, for `python manage.py import_site_content`.
 *
 *   node tools/export_frontend_content.cjs ../frontend site-content.json
 *
 * Uses the frontend's own TypeScript package to transpile the data files on the fly.
 */
const fs = require("fs");
const path = require("path");
const Module = require("module");

const frontend = path.resolve(process.argv[2] || "../frontend");
const outFile = path.resolve(process.argv[3] || "site-content.json");
const ts = require(path.join(frontend, "node_modules", "typescript"));
const src = path.join(frontend, "src");

// Resolve "@/x" to frontend/src/x and extension-less paths to .ts files.
const originalResolve = Module._resolveFilename;
Module._resolveFilename = function (request, parent, ...rest) {
  if (request.startsWith("@/")) request = path.join(src, request.slice(2));
  if ((request.startsWith(".") || path.isAbsolute(request)) && parent && !path.extname(request)) {
    const base = path.resolve(path.dirname(parent.filename), request);
    for (const candidate of [base + ".ts", path.join(base, "index.ts")]) if (fs.existsSync(candidate)) return candidate;
  }
  return originalResolve.call(this, request, parent, ...rest);
};
require.extensions[".ts"] = (module, filename) => {
  const { outputText } = ts.transpileModule(fs.readFileSync(filename, "utf8"), {
    compilerOptions: { module: ts.ModuleKind.CommonJS, target: ts.ScriptTarget.ES2020, esModuleInterop: true },
    fileName: filename,
  });
  module._compile(outputText, filename);
};

const data = (name) => require(path.join(src, "data", name + ".ts"));
const i18n = (lang, name) => require(path.join(src, "data", "i18n", lang, name + ".ts"));
const LANGS = ["es", "ar", "th", "hi", "vi", "id"];
const cap = (l) => l[0].toUpperCase() + l.slice(1);
const perLang = (fn) => Object.fromEntries(LANGS.map((l) => [l, fn(l)]));

const out = {
  exportedAt: new Date().toISOString(),
  languages: ["en", ...LANGS],
  blog: { en: data("blog").blogPosts, translations: perLang((l) => i18n(l, "blog")[`blogPosts${cap(l)}`] || []) },
  faq: { en: data("faq").faqCategories, translations: perLang((l) => i18n(l, "faq").faqCategories || []) },
  videos: {
    en: { featured: data("videos").featuredVideo, grid: data("videos").gridVideos },
    translations: perLang((l) => ({ featured: i18n(l, "videos").featuredVideo, grid: i18n(l, "videos").gridVideos || [] })),
  },
  glossary: { en: data("glossary").glossaryTerms, translations: perLang((l) => i18n(l, "glossary").glossaryTerms || []) },
  gallery: {
    en: { products: data("gallery").productGalleryItems, events: data("gallery").galleryEvents },
    translations: perLang((l) => {
      const g = i18n(l, "gallery");
      return { products: g.productGallery, events: g.galleryEvents, photos: g.galleryPhotos, videos: g.galleryVideos, certificates: g.galleryCertificates };
    }),
  },
};
fs.writeFileSync(outFile, JSON.stringify(out, null, 2));
const n = (x) => (Array.isArray(x) ? x.length : 0);
console.log(
  `Exported to ${outFile}: ${n(out.blog.en)} blog posts, ${n(out.faq.en)} FAQ categories, ${n(out.videos.en.grid)} videos, ` +
    `${n(out.glossary.en)} glossary terms, ${n(out.gallery.en.products)} gallery products, ${n(out.gallery.en.events)} gallery events`
);
