import { Metadata } from "next";
import { notFound } from "next/navigation";
import GlossaryTermPage from "@/views/glossary/GlossaryTermPage";
import { glossaryTerms } from "@/data/glossary";
import { loadGlossaryTerms } from "@/lib/content";
import { getLocale } from "@/i18n/server";
import { glossaryMessages } from "@/i18n/messages/glossary";

interface PageProps {
  params: Promise<{ slug: string }>;
}

export async function generateStaticParams() {
  return glossaryTerms.map((term) => ({ slug: term.slug }));
}

export async function generateMetadata({ params }: PageProps): Promise<Metadata> {
  const { slug } = await params;
  const locale = await getLocale();
  const term = (await loadGlossaryTerms(locale)).find((t) => t.slug === slug);
  if (!term) return {};

  return {
    title: glossaryMessages[locale].meta.termTitle(term.title),
    description: term.cardSummary,
    alternates: { canonical: `/glossary/${term.slug}` },
  };
}

export default async function GlossaryTermRoute({ params }: PageProps) {
  const { slug } = await params;
  const terms = await loadGlossaryTerms(await getLocale());
  const term = terms.find((t) => t.slug === slug);

  if (!term) {
    notFound();
  }

  return (
    <div className="min-h-screen flex flex-col bg-white">
      <GlossaryTermPage term={term} terms={terms} />
    </div>
  );
}
