import { Metadata } from "next";
import { notFound } from "next/navigation";
import ArticleDetailPage from "@/views/blog/ArticleDetailPage";
import { blogPosts } from "@/data/blog";
import { loadBlogPosts, loadGlossaryTerms } from "@/lib/content";
import { getLocale } from "@/i18n/server";
import { blogMessages } from "@/i18n/messages/blog";
import { linkGlossaryTerms } from "@/data/glossaryLinks";

/** Glossary terms in the page language and in English, for auto-linking terms in the article. */
async function glossaryTermLists(locale: Awaited<ReturnType<typeof getLocale>>) {
  return locale === "en"
    ? [await loadGlossaryTerms("en")]
    : Promise.all([loadGlossaryTerms(locale), loadGlossaryTerms("en")]);
}

interface PageProps {
  params: Promise<{ slug: string }>;
}

// Built-in slugs are prerendered; posts added in the backend later are rendered on request.
export async function generateStaticParams() {
  return blogPosts.map((post) => ({
    slug: post.slug,
  }));
}

export async function generateMetadata({
  params,
}: PageProps): Promise<Metadata> {
  const { slug } = await params;
  const locale = await getLocale();
  const post = (await loadBlogPosts(locale)).find((p) => p.slug === slug);
  if (!post) return {};

  return {
    title: `${post.title}${blogMessages[locale].meta.articleTitleSuffix}`,
    description: post.excerpt,
  };
}

export default async function BlogArticleRoute({ params }: PageProps) {
  const { slug } = await params;
  const locale = await getLocale();
  const posts = await loadBlogPosts(locale);
  const post = posts.find((p) => p.slug === slug);

  if (!post) {
    notFound();
  }

  return (
    <div className="min-h-screen flex flex-col bg-white">
      <ArticleDetailPage post={linkGlossaryTerms(post, locale, await glossaryTermLists(locale))} posts={posts} />
    </div>
  );
}
