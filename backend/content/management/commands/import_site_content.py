"""
Fill the content tables from the JSON written by tools/export_frontend_content.cjs.

    python manage.py import_site_content tools/site-content.json --public ../frontend/public --replace

Images referenced by the website ("/assests/...") are copied from the frontend's public folder into MEDIA_ROOT.
"""

import json
from datetime import date
from pathlib import Path

from django.core.files import File
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from content import models as m

SECTIONS = ["blog", "faq", "videos", "glossary", "gallery"]


class Command(BaseCommand):
    help = "Import the website's Media content (exported from the frontend) into the database."

    def add_arguments(self, parser):
        parser.add_argument("json_file")
        parser.add_argument("--public", default="../frontend/public", help="The frontend's public folder (for images).")
        parser.add_argument("--replace", action="store_true", help="Delete existing content of the imported sections first.")
        parser.add_argument("--only", nargs="*", choices=SECTIONS, help="Import only these sections.")

    def handle(self, json_file, public, replace, only, **opts):
        self.public = Path(public).resolve()
        if not self.public.is_dir():
            raise CommandError(f"Public folder not found: {self.public}")
        data = json.loads(Path(json_file).read_text(encoding="utf-8"))
        self.missing = []
        sections = only or SECTIONS
        with transaction.atomic():
            for section in sections:
                if replace:
                    self.clear(section)
                getattr(self, f"import_{section}")(data[section])
                self.stdout.write(self.style.SUCCESS(f"Imported {section}"))
        for path in self.missing:
            self.stdout.write(self.style.WARNING(f"Image not found, skipped: {path}"))

    # ------------------------------------------------------------------ helpers
    def clear(self, section):
        model = {"blog": m.BlogPost, "faq": m.FaqCategory, "videos": m.Video, "glossary": m.GlossaryTerm}.get(section)
        if model:
            model.objects.all().delete()
        elif section == "gallery":
            m.GalleryEvent.objects.all().delete()
            m.GalleryProduct.objects.all().delete()

    def attach(self, field, url, upload_dir=None):
        """Copy /assests/... from the frontend's public folder into the image field."""
        if not url:
            return
        source = self.public / url.lstrip("/")
        if not source.is_file():
            self.missing.append(url)
            return
        with source.open("rb") as fh:
            field.save(source.name, File(fh), save=False)  # the field's upload_to adds the folder

    @staticmethod
    def by_id(items, key="id"):
        return {item[key]: item for item in items or [] if key in item}

    # ------------------------------------------------------------------ blog
    @staticmethod
    def article_body(content):
        parts = [content.get("leadParagraph", "")]
        for section in content.get("sections", []):
            parts.append(f"## {section['title']} {{#{section['id']}}}")
            parts.extend(section.get("paragraphs", []))
        return "\n\n".join(p for p in parts if p)

    def blog_translation(self, post, lang, t):
        content = t.get("content") or {}
        middle = content.get("middleImage") or {}
        m.BlogPostTranslation.objects.create(
            post=post, language=lang, title=t.get("title", ""), read_time=t.get("readTime", ""),
            category=t.get("category", ""), excerpt=t.get("excerpt", ""),
            body=self.article_body(content) if content else "", callout=content.get("calloutText", ""),
            middle_image_alt=middle.get("alt", ""), middle_image_badge=middle.get("badge", ""),
        )

    def import_blog(self, data):
        translations = {lang: self.by_id(items, "slug") for lang, items in data["translations"].items()}
        for item in data["en"]:
            post = m.BlogPost(
                slug=item["slug"], published_at=date.fromisoformat(item["publishedAt"]),
                filter_category=item["filterCategory"], is_featured=bool(item.get("isFeatured")),
            )
            self.attach(post.cover_image, item.get("image"), "blog/")
            middle = (item.get("content") or {}).get("middleImage")
            if middle:
                self.attach(post.middle_image, middle.get("src"), "blog/")
            post.save()
            self.blog_translation(post, "en", item)
            for lang, items in translations.items():
                if item["slug"] in items:
                    self.blog_translation(post, lang, items[item["slug"]])

    # ------------------------------------------------------------------ FAQ
    def import_faq(self, data):
        translations = {lang: self.by_id(items) for lang, items in data["translations"].items()}
        for order, cat in enumerate(data["en"]):
            category = m.FaqCategory.objects.create(key=cat["id"], topic_number=cat["topicNumber"], order=order)
            for lang, source in [("en", cat)] + [(l, t[cat["id"]]) for l, t in translations.items() if cat["id"] in t]:
                m.FaqCategoryTranslation.objects.create(
                    category=category, language=lang,
                    topic_name=source.get("topicName") or cat["topicName"], heading=source.get("heading") or cat["heading"],
                )
                for i, qa in enumerate(source.get("items") or []):
                    m.FaqItem.objects.create(category=category, language=lang, order=i, question=qa["question"], answer=qa["answer"])

    # ------------------------------------------------------------------ videos
    def import_videos(self, data):
        featured = data["en"]["featured"]
        translations = {lang: (self.by_id(t["grid"]), t.get("featured") or {}) for lang, t in data["translations"].items()}
        for order, item in enumerate(data["en"]["grid"]):
            video = m.Video(
                key=item["id"], youtube_id=item["youtubeId"], video_url=item.get("videoUrl", ""),
                category=item["category"], order=order, is_featured=item["id"] == featured["id"],
            )
            self.attach(video.thumbnail, item.get("thumbnail"), "videos/")
            video.save()
            rows = [("en", item, featured if video.is_featured else {})]
            rows += [(l, grid[item["id"]], feat if video.is_featured else {}) for l, (grid, feat) in translations.items() if item["id"] in grid]
            for lang, t, feat in rows:
                m.VideoTranslation.objects.create(
                    video=video, language=lang, title=t.get("title", ""), tag=t.get("tag", ""), description=t.get("description", ""),
                    featured_tag=feat.get("tag", ""), featured_description=feat.get("description", ""),
                )

    # ------------------------------------------------------------------ glossary
    def import_glossary(self, data):
        translations = {lang: self.by_id(items, "slug") for lang, items in data["translations"].items()}
        for order, item in enumerate(data["en"]):
            term = m.GlossaryTerm.objects.create(slug=item["slug"], order=order, related=", ".join(item.get("related", [])))
            for lang, t in [("en", item)] + [(l, tr[item["slug"]]) for l, tr in translations.items() if item["slug"] in tr]:
                m.GlossaryTermTranslation.objects.create(
                    term=term, language=lang, title=t.get("title", ""), pronunciation=t.get("pronunciation") or "",
                    card_summary=t.get("cardSummary", ""), intro=t.get("intro", ""), category=t.get("category", ""),
                    simple_terms=t.get("simpleTerms", ""), sections=t.get("sections") or [], sources=t.get("sources") or [],
                )

    # ------------------------------------------------------------------ galleries
    def import_gallery(self, data):
        tr = data["translations"]
        langs = list(tr)

        def child_translations(source_key, item_id, fields):
            out = {}
            for lang in langs:
                t = self.by_id(tr[lang].get(source_key)).get(item_id)
                if t:
                    values = {f: t[k] for f, k in fields.items() if t.get(k)}
                    if values:
                        out[lang] = values
            return out

        # Photo gallery events
        for order, ev in enumerate(data["en"]["events"]):
            event = m.GalleryEvent(slug=ev["slug"], year=ev["year"], order=order)
            video = ev.get("video")
            if video:
                event.video_youtube_id, event.video_url = video["youtubeId"], video.get("videoUrl", "")
                self.attach(event.video_thumbnail, video.get("thumbnail"), "events/videos/")
            event.save()
            for lang in ["en"] + langs:
                t = ev if lang == "en" else self.by_id(tr[lang].get("events")).get(ev["id"])
                v = video if lang == "en" else (self.by_id(tr[lang].get("videos")).get(video["id"]) if video else None)
                if not t and not v:
                    continue
                t, v = t or {}, v or {}
                m.GalleryEventTranslation.objects.create(
                    event=event, language=lang, title=t.get("title") or ev["title"], filter_label=t.get("filterLabel") or ev["filterLabel"],
                    location=t.get("location") or ev["location"], eyebrow=t.get("eyebrow", ""),
                    video_title=v.get("title", ""), video_eyebrow=v.get("eyebrow", ""), video_description=v.get("description", ""),
                )
            for i, photo in enumerate(ev.get("photos", [])):
                obj = m.GalleryPhoto(event=event, order=i, title=photo["title"], eyebrow=photo.get("eyebrow", ""),
                                     translations=child_translations("photos", photo["id"], {"title": "title", "eyebrow": "eyebrow"}))
                self.attach(obj.image, photo["image"], "events/")
                if obj.image:
                    obj.save()
            for i, cert in enumerate(ev.get("certificates") or []):
                obj = m.GalleryCertificate(event=event, order=i, title=cert["title"], eyebrow=cert.get("eyebrow", ""),
                                           translations=child_translations("certificates", cert["id"], {"title": "title", "eyebrow": "eyebrow"}))
                self.attach(obj.image, cert["image"], "events/certificates/")
                if obj.image:
                    obj.save()

        # Product gallery
        for order, prod in enumerate(data["en"]["products"]):
            product = m.GalleryProduct(key=prod["id"], link=prod["link"], category=prod["category"], order=order)
            self.attach(product.card_image, prod.get("image"), "product-gallery/")
            product.save()
            view_tr = {}
            for lang in ["en"] + langs:
                t = prod if lang == "en" else self.by_id(tr[lang].get("products")).get(prod["id"])
                if not t:
                    continue
                m.GalleryProductTranslation.objects.create(
                    product=product, language=lang, title=t.get("title") or prod["title"], subtitle=t.get("subtitle") or prod["subtitle"],
                    filter_label=t.get("filterLabel") or prod["filterLabel"], description=t.get("description") or prod["description"],
                    designed_for=t.get("designedFor") or prod["designedFor"],
                )
                if lang != "en":
                    for v in t.get("views") or []:
                        values = {k2: v[k] for k, k2 in [("title", "title"), ("viewTag", "view_tag"), ("description", "description")] if v.get(k)}
                        if values:
                            view_tr.setdefault(v["id"], {})[lang] = values
            for i, view in enumerate(prod.get("views", [])):
                obj = m.GalleryProductView(product=product, order=i, view_tag=view["viewTag"], title=view["title"],
                                           description=view.get("description", ""), translations=view_tr.get(view["id"], {}))
                self.attach(obj.image, view["image"], "product-gallery/")
                if obj.image:
                    obj.save()
