"""
Build the JSON the website uses, in the exact shapes of the frontend's TypeScript types
(src/data/blog.ts, faq.ts, videos.ts, gallery.ts, glossary.ts), for one language.
Any text missing in that language falls back to English.
"""

import re

from django.utils.text import slugify

from . import models as m

LANG_CODES = {code for code, _ in m.LANGUAGES}


def pick_rows(rows, lang):
    """(row in `lang` or None, English row or first row) from a translations list."""
    by_lang = {r.language: r for r in rows}
    english = by_lang.get("en") or (rows[0] if rows else None)
    return by_lang.get(lang), english


def text(row, english, field):
    value = getattr(row, field, "") if row else ""
    return value if value not in ("", None, []) else getattr(english, field, "")


def child_text(obj, lang, field):
    if lang != "en":
        value = (obj.translations or {}).get(lang, {}).get(field)
        if value:
            return value
    return getattr(obj, field)


class Builder:
    def __init__(self, request, lang):
        self.request = request
        self.lang = lang if lang in LANG_CODES else "en"

    def image(self, field):
        return self.request.build_absolute_uri(field.url) if field else ""

    # ----------------------------------------------------------------------- blog
    def blog(self):
        posts = m.BlogPost.objects.filter(is_published=True).prefetch_related("translations")
        return [p for p in (self.blog_post(post) for post in posts) if p]

    def blog_post(self, post):
        row, english = pick_rows(list(post.translations.all()), self.lang)
        tr = row if row and row.body.strip() else english  # the article text is used as a whole
        if not tr:
            return None
        content = parse_article(tr.body)
        callout = text(tr, english, "callout")
        if callout:
            content["calloutText"] = callout
        if post.middle_image:
            content["middleImage"] = {
                "src": self.image(post.middle_image),
                "alt": text(tr, english, "middle_image_alt"),
                "badge": text(tr, english, "middle_image_badge"),
            }
        return {
            "slug": post.slug,
            "title": text(row, english, "title"),
            "readTime": text(row, english, "read_time"),
            "publishedAt": post.published_at.isoformat(),
            "category": text(row, english, "category"),
            "filterCategory": post.filter_category,
            "excerpt": text(row, english, "excerpt"),
            "image": self.image(post.cover_image),
            "isFeatured": post.is_featured,
            "content": content,
        }

    # ----------------------------------------------------------------------- FAQ
    def faq(self):
        out = []
        for cat in m.FaqCategory.objects.filter(is_published=True).prefetch_related("translations", "items"):
            row, english = pick_rows(list(cat.translations.all()), self.lang)
            items = [i for i in cat.items.all() if i.language == self.lang] or [i for i in cat.items.all() if i.language == "en"]
            out.append({
                "id": cat.key,
                "topicNumber": cat.topic_number,
                "topicName": text(row, english, "topic_name"),
                "heading": text(row, english, "heading"),
                "items": [{"question": i.question, "answer": i.answer} for i in items],
            })
        return out

    # ----------------------------------------------------------------------- videos
    def video(self, video, featured=False):
        row, english = pick_rows(list(video.translations.all()), self.lang)
        item = {
            "id": video.key,
            "title": text(row, english, "title"),
            "tag": text(row, english, "tag"),
            "category": video.category,
            "description": text(row, english, "description"),
            "thumbnail": self.image(video.thumbnail) or f"https://i.ytimg.com/vi/{video.youtube_id}/hqdefault.jpg",
            "youtubeId": video.youtube_id,
        }
        if video.video_url:
            item["videoUrl"] = video.video_url
        if featured:
            item["isFeatured"] = True
            item["tag"] = text(row, english, "featured_tag") or item["tag"]
            item["description"] = text(row, english, "featured_description") or item["description"]
        return item

    def videos(self):
        videos = list(m.Video.objects.filter(is_published=True).prefetch_related("translations"))
        featured = next((v for v in videos if v.is_featured), videos[0] if videos else None)
        return {"featured": self.video(featured, featured=True) if featured else None, "grid": [self.video(v) for v in videos]}

    # ----------------------------------------------------------------------- glossary
    def glossary(self):
        out = []
        for term in m.GlossaryTerm.objects.filter(is_published=True).prefetch_related("translations"):
            row, english = pick_rows(list(term.translations.all()), self.lang)
            if not english:
                continue
            item = {
                "slug": term.slug,
                "title": text(row, english, "title"),
                "cardSummary": text(row, english, "card_summary"),
                "intro": text(row, english, "intro"),
                "category": text(row, english, "category"),
                "simpleTerms": text(row, english, "simple_terms"),
                "sections": text(row, english, "sections"),
                "sources": text(row, english, "sources") or [],
                "related": [s.strip() for s in term.related.split(",") if s.strip()],
            }
            # A translation may leave the pronunciation out on purpose (it is English-specific).
            pronunciation = row.pronunciation if row else english.pronunciation
            if pronunciation:
                item["pronunciation"] = pronunciation
            out.append(item)
        return out

    # ----------------------------------------------------------------------- photo gallery
    def photo_gallery(self):
        out = []
        events = m.GalleryEvent.objects.filter(is_published=True).prefetch_related("translations", "photos", "certificates")
        for ev in events:
            row, english = pick_rows(list(ev.translations.all()), self.lang)
            item = {
                "id": ev.slug,
                "slug": ev.slug,
                "title": text(row, english, "title"),
                "filterLabel": text(row, english, "filter_label"),
                "location": text(row, english, "location"),
                "year": ev.year,
                "eyebrow": text(row, english, "eyebrow"),
                "photos": [
                    {"id": f"{ev.slug}-{p.pk}", "title": child_text(p, self.lang, "title"), "eyebrow": child_text(p, self.lang, "eyebrow"), "image": self.image(p.image)}
                    for p in ev.photos.all()
                ],
            }
            certificates = [
                {"id": f"{ev.slug}-certificate-{c.pk}", "title": child_text(c, self.lang, "title"), "eyebrow": child_text(c, self.lang, "eyebrow"), "image": self.image(c.image)}
                for c in ev.certificates.all()
            ]
            if certificates:
                item["certificates"] = certificates
            if ev.video_youtube_id:
                item["video"] = {
                    "id": f"{ev.slug}-video",
                    "title": text(row, english, "video_title"),
                    "eyebrow": text(row, english, "video_eyebrow"),
                    "description": text(row, english, "video_description"),
                    "thumbnail": self.image(ev.video_thumbnail) or f"https://i.ytimg.com/vi/{ev.video_youtube_id}/hqdefault.jpg",
                    "youtubeId": ev.video_youtube_id,
                    "videoUrl": ev.video_url or f"https://youtube.com/shorts/{ev.video_youtube_id}",
                }
            out.append(item)
        return out

    # ----------------------------------------------------------------------- product gallery
    def product_gallery(self):
        out = []
        for prod in m.GalleryProduct.objects.filter(is_published=True).prefetch_related("translations", "views"):
            row, english = pick_rows(list(prod.translations.all()), self.lang)
            out.append({
                "id": prod.key,
                "title": text(row, english, "title"),
                "subtitle": text(row, english, "subtitle"),
                "description": text(row, english, "description"),
                "designedFor": text(row, english, "designed_for"),
                "image": self.image(prod.card_image),
                "link": prod.link,
                "category": prod.category,
                "filterLabel": text(row, english, "filter_label"),
                "views": [
                    {
                        "id": f"{prod.key}-{v.pk}",
                        "title": child_text(v, self.lang, "title"),
                        "viewTag": child_text(v, self.lang, "view_tag"),
                        "image": self.image(v.image),
                        "description": child_text(v, self.lang, "description"),
                    }
                    for v in prod.views.all()
                ],
            })
        return out


HEADING = re.compile(r"^##\s+(.+?)(?:\s*\{#([\w-]+)\})?\s*$")


def parse_article(body: str) -> dict:
    """
    Plain-text article → {leadParagraph, sections[{id, title, paragraphs}]}.
    Text before the first "## " heading is the intro; paragraphs are separated by empty lines.
    """
    lead_lines, sections, used = [], [], set()
    current = None
    paragraphs, buffer = [], []

    def flush():
        if buffer:
            paragraphs.append(" ".join(line.strip() for line in buffer).strip())
            buffer.clear()

    for line in body.replace("\r\n", "\n").split("\n"):
        heading = HEADING.match(line.strip())
        if heading:
            flush()
            if current is None:
                lead_lines.extend(paragraphs)
            else:
                current["paragraphs"] = paragraphs
            paragraphs = []
            title, sid = heading.group(1).strip(), heading.group(2) or slugify(heading.group(1)) or "section"
            base, n = sid, 2
            while sid in used:
                sid, n = f"{base}-{n}", n + 1
            used.add(sid)
            current = {"id": sid, "title": title, "paragraphs": []}
            sections.append(current)
        elif line.strip():
            buffer.append(line)
        else:
            flush()
    flush()
    if current is None:
        lead_lines.extend(paragraphs)
    else:
        current["paragraphs"] = paragraphs

    lead = lead_lines[0] if lead_lines else ""
    if len(lead_lines) > 1:  # more than one intro paragraph: keep the rest at the top of the article
        sections.insert(0, {"id": "introduction", "title": "", "paragraphs": lead_lines[1:]})
    return {"leadParagraph": lead, "sections": sections}
