/**
 * Media content (Blog, Product Gallery, Photo Gallery, Videos, FAQ, Glossary) from the Django backend.
 *
 * Server-side only: called from the route pages, which pass the result to the views.
 * Each function returns the same shapes as the built-in data in src/data/*.ts. If the backend is
 * unreachable or answers with an error, the built-in content is used instead, so the site never breaks.
 * Responses are cached and refreshed every REVALIDATE_SECONDS, so admin edits appear within a minute.
 */

import { Base_Url } from "@/components/BaseUrl";
import type { Locale } from "@/i18n/config";
import { type BlogPost, getBlogPosts } from "@/data/blog";
import { type FaqCategory, getFaqCategories } from "@/data/faq";
import { type VideoItem, getFeaturedVideo, getGridVideos } from "@/data/videos";
import { type GlossaryTerm, getGlossaryTerms, sortGlossaryTerms } from "@/data/glossary";
import { type EventItem, type ProductGalleryItem, getGalleryEvents, getProductGalleryItems } from "@/data/gallery";

const REVALIDATE_SECONDS = 60;
const TIMEOUT_MS = 5000;

async function fetchContent<T>(section: string, locale: Locale, isValid: (data: unknown) => boolean): Promise<T | null> {
  try {
    const res = await fetch(`${Base_Url}/api/content/${section}/?lang=${locale}`, {
      next: { revalidate: REVALIDATE_SECONDS, tags: ["content", `content-${section}`] },
      signal: AbortSignal.timeout(TIMEOUT_MS),
    });
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const data: unknown = await res.json();
    if (!isValid(data)) throw new Error("unexpected response");
    return data as T;
  } catch (error) {
    console.warn(`[content] ${section} (${locale}) from the backend failed, using built-in content:`, (error as Error).message);
    return null;
  }
}

const nonEmptyList = (data: unknown) => Array.isArray(data) && data.length > 0;

export async function loadBlogPosts(locale: Locale): Promise<BlogPost[]> {
  return (await fetchContent<BlogPost[]>("blog", locale, nonEmptyList)) ?? getBlogPosts(locale);
}

export async function loadFaqCategories(locale: Locale): Promise<FaqCategory[]> {
  return (await fetchContent<FaqCategory[]>("faq", locale, nonEmptyList)) ?? getFaqCategories(locale);
}

export async function loadVideos(locale: Locale): Promise<{ featured: VideoItem; grid: VideoItem[] }> {
  const data = await fetchContent<{ featured: VideoItem | null; grid: VideoItem[] }>(
    "videos",
    locale,
    (d) => !!d && typeof d === "object" && nonEmptyList((d as { grid?: unknown }).grid)
  );
  if (data?.featured) return { featured: data.featured, grid: data.grid };
  return { featured: getFeaturedVideo(locale), grid: getGridVideos(locale) };
}

/** Glossary terms, sorted A–Z for the language (the order of the index and of previous / next links). */
export async function loadGlossaryTerms(locale: Locale): Promise<GlossaryTerm[]> {
  const terms = await fetchContent<GlossaryTerm[]>("glossary", locale, nonEmptyList);
  return terms ? sortGlossaryTerms(terms, locale) : getGlossaryTerms(locale);
}

export async function loadGalleryEvents(locale: Locale): Promise<EventItem[]> {
  return (await fetchContent<EventItem[]>("photo-gallery", locale, nonEmptyList)) ?? getGalleryEvents(locale);
}

export async function loadProductGallery(locale: Locale): Promise<ProductGalleryItem[]> {
  return (await fetchContent<ProductGalleryItem[]>("product-gallery", locale, nonEmptyList)) ?? getProductGalleryItems(locale);
}
