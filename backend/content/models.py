"""
Website content shown under the "Media" menu: Blog, Product Gallery, Photo Gallery, Videos, FAQ, Glossary.

Pattern used throughout:
- The main model holds what is shared by all languages (slug, images, order, links, publish flag).
- A "...Translation" model holds the text, one row per language. The English row is required;
  any other language without a row (or with an empty field) falls back to English on the website.
- Small child items (gallery photo captions, product views) keep their English text in normal fields
  and other languages in a `translations` JSON field: {"th": {"title": "…"}, "es": {…}}.
"""

from django.db import models

LANGUAGES = [
    ("en", "English"),
    ("th", "Thai"),
    ("ar", "Arabic"),
    ("hi", "Hindi"),
    ("vi", "Vietnamese"),
    ("id", "Indonesian"),
    ("es", "Spanish"),
]
TRANSLATIONS_HELP = 'Other languages, e.g. {"th": {"title": "…"}, "es": {"title": "…"}}. Missing text shows in English.'


class Publishable(models.Model):
    order = models.PositiveIntegerField(default=0, help_text="Lower numbers show first.")
    is_published = models.BooleanField(default=True, help_text="Untick to hide it from the website.")
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True
        ordering = ["order", "pk"]


class Translation(models.Model):
    language = models.CharField(max_length=5, choices=LANGUAGES, default="en")

    class Meta:
        abstract = True


# --------------------------------------------------------------------------- Blog
class BlogPost(models.Model):
    class FilterCategory(models.TextChoices):
        TECHNOLOGY = "Technology"
        APPLICATIONS = "Applications"
        FACILITY_PLANNING = "Facility planning"

    slug = models.SlugField(max_length=200, unique=True, help_text="Part of the article URL: /blog/<slug>")
    published_at = models.DateField()
    filter_category = models.CharField(max_length=40, choices=FilterCategory.choices, default=FilterCategory.APPLICATIONS)
    cover_image = models.ImageField(upload_to="blog/", help_text="16:9 image, e.g. 2000×1125.")
    middle_image = models.ImageField(upload_to="blog/", blank=True, help_text="Optional image inside the article.")
    is_featured = models.BooleanField(default=False, help_text="Shown large at the top of the blog page.")
    is_published = models.BooleanField(default=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-published_at", "pk"]

    def __str__(self):
        return self.slug


class BlogPostTranslation(Translation):
    post = models.ForeignKey(BlogPost, related_name="translations", on_delete=models.CASCADE)
    title = models.CharField(max_length=300)
    read_time = models.CharField(max_length=40, blank=True, help_text='e.g. "4 MIN READ"')
    category = models.CharField(max_length=100, blank=True, help_text='Label above the title, e.g. "PUBLIC HEALTH"')
    excerpt = models.TextField(blank=True)
    body = models.TextField(
        help_text=(
            "Article text. The first paragraph is the intro. Start each section with a line "
            '"## Section title" (optionally "## Section title {#section-id}"). Separate paragraphs with an '
            "empty line. Links: [text](https://…). Bold: **text**."
        )
    )
    callout = models.TextField(blank=True, help_text="Optional highlighted quote.")
    middle_image_alt = models.CharField(max_length=300, blank=True)
    middle_image_badge = models.CharField(max_length=120, blank=True)

    class Meta:
        unique_together = [("post", "language")]

    def __str__(self):
        return f"{self.get_language_display()}: {self.title}"


# --------------------------------------------------------------------------- FAQ
class FaqCategory(Publishable):
    key = models.SlugField(max_length=80, unique=True)
    topic_number = models.CharField(max_length=10, help_text='e.g. "01"')

    class Meta(Publishable.Meta):
        verbose_name = "FAQ category"
        verbose_name_plural = "FAQ categories"

    def __str__(self):
        return f"{self.topic_number} {self.key}"


class FaqCategoryTranslation(Translation):
    category = models.ForeignKey(FaqCategory, related_name="translations", on_delete=models.CASCADE)
    topic_name = models.CharField(max_length=150)
    heading = models.CharField(max_length=200)

    class Meta:
        unique_together = [("category", "language")]


class FaqItem(models.Model):
    category = models.ForeignKey(FaqCategory, related_name="items", on_delete=models.CASCADE)
    language = models.CharField(max_length=5, choices=LANGUAGES, default="en")
    order = models.PositiveIntegerField(default=0)
    question = models.CharField(max_length=300)
    answer = models.TextField(help_text="Separate paragraphs with an empty line.")

    class Meta:
        ordering = ["language", "order", "pk"]
        verbose_name = "FAQ question"


# --------------------------------------------------------------------------- Videos
class Video(Publishable):
    class Category(models.TextChoices):
        TECHNOLOGY = "Technology"
        SYSTEMS = "Systems"
        APPLICATIONS = "Applications"

    key = models.SlugField(max_length=80, unique=True)
    youtube_id = models.CharField(max_length=40, help_text="The ID in the YouTube link, e.g. dEqYjJIZciQ")
    video_url = models.URLField(blank=True, help_text="Optional full YouTube link (playlist / Shorts).")
    thumbnail = models.ImageField(upload_to="videos/", blank=True, help_text="Leave empty to use YouTube's thumbnail.")
    category = models.CharField(max_length=20, choices=Category.choices, default=Category.TECHNOLOGY)
    is_featured = models.BooleanField(default=False, help_text="The large video at the top of the Videos page.")

    def __str__(self):
        return self.key


class VideoTranslation(Translation):
    video = models.ForeignKey(Video, related_name="translations", on_delete=models.CASCADE)
    title = models.CharField(max_length=300)
    tag = models.CharField(max_length=120, blank=True)
    description = models.TextField(blank=True)
    featured_tag = models.CharField(max_length=120, blank=True, help_text="Tag when shown as the featured video.")
    featured_description = models.TextField(blank=True, help_text="Description when shown as the featured video.")

    class Meta:
        unique_together = [("video", "language")]


# --------------------------------------------------------------------------- Glossary
class GlossaryTerm(Publishable):
    slug = models.SlugField(max_length=120, unique=True, help_text="Part of the URL: /glossary/<slug>")
    related = models.CharField(max_length=500, blank=True, help_text="Slugs of related terms, comma separated.")

    def __str__(self):
        return self.slug


class GlossaryTermTranslation(Translation):
    term = models.ForeignKey(GlossaryTerm, related_name="translations", on_delete=models.CASCADE)
    title = models.CharField(max_length=200)
    pronunciation = models.CharField(max_length=120, blank=True)
    card_summary = models.TextField(help_text="One line shown on the glossary cards.")
    intro = models.TextField()
    category = models.CharField(max_length=120, help_text='e.g. "WASTE STREAMS"')
    simple_terms = models.TextField(help_text='The "In simple terms" box.')
    sections = models.JSONField(
        default=list,
        help_text=(
            "Advanced: the term page sections as JSON — "
            '[{"id": "…", "title": "…", "navTitle": "…", "blocks": [{"type": "p", "text": "…"}, …]}]. '
            "Block types: p, h3, definition, bullets, numbered, cta, faq."
        ),
    )
    sources = models.JSONField(default=list, blank=True, help_text='[{"label": "…", "href": "https://…"}]')

    class Meta:
        unique_together = [("term", "language")]


# --------------------------------------------------------------------------- Photo gallery
class GalleryEvent(Publishable):
    slug = models.SlugField(max_length=120, unique=True)
    year = models.CharField(max_length=20)
    video_youtube_id = models.CharField(max_length=40, blank=True, help_text="Optional YouTube video / Short for the event.")
    video_url = models.URLField(blank=True)
    video_thumbnail = models.ImageField(upload_to="events/videos/", blank=True)

    class Meta(Publishable.Meta):
        verbose_name = "photo gallery event"

    def __str__(self):
        return self.slug


class GalleryEventTranslation(Translation):
    event = models.ForeignKey(GalleryEvent, related_name="translations", on_delete=models.CASCADE)
    title = models.CharField(max_length=200)
    filter_label = models.CharField(max_length=80, help_text="Short name on the filter button.")
    location = models.CharField(max_length=200)
    eyebrow = models.CharField(max_length=200, blank=True)
    video_title = models.CharField(max_length=300, blank=True)
    video_eyebrow = models.CharField(max_length=200, blank=True)
    video_description = models.TextField(blank=True)

    class Meta:
        unique_together = [("event", "language")]


class GalleryPhoto(models.Model):
    event = models.ForeignKey(GalleryEvent, related_name="photos", on_delete=models.CASCADE)
    order = models.PositiveIntegerField(default=0)
    image = models.ImageField(upload_to="events/")
    title = models.CharField(max_length=200, help_text="Caption (English).")
    eyebrow = models.CharField(max_length=200, blank=True)
    translations = models.JSONField(default=dict, blank=True, help_text=TRANSLATIONS_HELP)

    class Meta:
        ordering = ["order", "pk"]


class GalleryCertificate(models.Model):
    event = models.ForeignKey(GalleryEvent, related_name="certificates", on_delete=models.CASCADE)
    order = models.PositiveIntegerField(default=0)
    image = models.ImageField(upload_to="events/certificates/")
    title = models.CharField(max_length=200)
    eyebrow = models.CharField(max_length=200, blank=True)
    translations = models.JSONField(default=dict, blank=True, help_text=TRANSLATIONS_HELP)

    class Meta:
        ordering = ["order", "pk"]


# --------------------------------------------------------------------------- Product gallery
class GalleryProduct(Publishable):
    class Category(models.TextChoices):
        POINT_OF_SOURCE = "Point of source"
        HOSPITAL_EFFLUENT = "Hospital effluent"
        DISINFECTION = "Disinfection"

    key = models.SlugField(max_length=40, unique=True)
    link = models.CharField(max_length=300, help_text="Product page, e.g. /products/biomedical-liquid-waste-treatment-system")
    category = models.CharField(max_length=40, choices=Category.choices)
    card_image = models.ImageField(upload_to="product-gallery/", help_text="Square photo for the product card.")

    class Meta(Publishable.Meta):
        verbose_name = "product gallery product"

    def __str__(self):
        return self.key


class GalleryProductTranslation(Translation):
    product = models.ForeignKey(GalleryProduct, related_name="translations", on_delete=models.CASCADE)
    title = models.CharField(max_length=200)
    subtitle = models.CharField(max_length=200)
    filter_label = models.CharField(max_length=80)
    description = models.TextField()
    designed_for = models.CharField(max_length=300, help_text='Items separated by " • "')

    class Meta:
        unique_together = [("product", "language")]


class GalleryProductView(models.Model):
    product = models.ForeignKey(GalleryProduct, related_name="views", on_delete=models.CASCADE)
    order = models.PositiveIntegerField(default=0)
    image = models.ImageField(upload_to="product-gallery/")
    view_tag = models.CharField(max_length=80, help_text='e.g. "Front View"')
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    translations = models.JSONField(default=dict, blank=True, help_text=TRANSLATIONS_HELP)

    class Meta:
        ordering = ["order", "pk"]
