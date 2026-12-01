import { Metadata } from "next";
import PhotoGalleryPage from "@/views/photo-gallery/PhotoGalleryPage";
import { getLocale } from "@/i18n/server";
import { photoGalleryMessages } from "@/i18n/messages/gallery";
import { loadGalleryEvents } from "@/lib/content";

export async function generateMetadata(): Promise<Metadata> {
  const { meta } = photoGalleryMessages[await getLocale()];
  return {
    title: meta.title,
    description: meta.description,
  };
}

export default async function PhotoGallery() {
  const events = await loadGalleryEvents(await getLocale());
  return (
    <div className="min-h-screen flex flex-col bg-white">
      <PhotoGalleryPage events={events} />
    </div>
  );
}
