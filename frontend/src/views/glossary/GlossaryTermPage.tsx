import React from "react";
import { GlossaryTerm, sortedGlossaryTerms } from "@/data/glossary";
import GlossaryTermHero from "./includes/GlossaryTermHero";
import GlossaryTermBody from "./includes/GlossaryTermBody";
import GlossaryRelatedSection from "./includes/GlossaryRelatedSection";
import BottomCtaBanner from "@/components/common/BottomCtaBanner";

export default function GlossaryTermPage({
  term = sortedGlossaryTerms[0],
  terms,
}: {
  term?: GlossaryTerm;
  /** All terms A–Z in the page language, for previous / next and related links. */
  terms?: GlossaryTerm[];
}) {
  return (
    <div className="min-h-screen bg-white">
      {/* 1. Hero + "In simple terms" */}
      <GlossaryTermHero term={term} />

      {/* 2. Guide nav + numbered sections */}
      <GlossaryTermBody term={term} terms={terms} />

      {/* 3. Related terms */}
      <GlossaryRelatedSection term={term} terms={terms} />

      {/* 4. Bottom CTA Banner */}
      <BottomCtaBanner />
    </div>
  );
}
