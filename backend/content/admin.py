from django import forms
from django.contrib import admin
from django.core.exceptions import ValidationError
from django.utils.html import format_html

from . import models as m


class EnglishRequiredFormSet(forms.models.BaseInlineFormSet):
    """Every item needs an English translation (the fallback for all other languages)."""

    def clean(self):
        super().clean()
        languages = [
            f.cleaned_data.get("language")
            for f in self.forms
            if f.cleaned_data and not f.cleaned_data.get("DELETE")
        ]
        if "en" not in languages:
            raise ValidationError("Add the English text (other languages fall back to it).")
        if len(languages) != len(set(languages)):
            raise ValidationError("Each language can only be added once.")


class TranslationInline(admin.StackedInline):
    formset = EnglishRequiredFormSet
    extra = 0
    min_num = 1


def thumb(image, size=80):
    if not image:
        return "—"
    return format_html('<img src="{}" style="height:{}px;border-radius:6px;object-fit:cover" />', image.url, size)


# --------------------------------------------------------------------------- Blog
class BlogPostTranslationInline(TranslationInline):
    model = m.BlogPostTranslation
    fields = ["language", "title", "category", "read_time", "excerpt", "body", "callout", "middle_image_alt", "middle_image_badge"]


@admin.register(m.BlogPost)
class BlogPostAdmin(admin.ModelAdmin):
    list_display = ["cover", "title", "published_at", "filter_category", "is_featured", "is_published", "languages"]
    list_display_links = ["cover", "title"]
    list_filter = ["is_published", "is_featured", "filter_category"]
    list_editable = ["is_featured", "is_published"]
    search_fields = ["slug", "translations__title"]
    date_hierarchy = "published_at"
    inlines = [BlogPostTranslationInline]
    fields = ["slug", "published_at", "filter_category", "cover_image", "middle_image", "is_featured", "is_published"]

    @admin.display(description="Cover")
    def cover(self, obj):
        return thumb(obj.cover_image, 45)

    @admin.display(description="Title")
    def title(self, obj):
        row = next((t for t in obj.translations.all() if t.language == "en"), None)
        return row.title if row else obj.slug

    @admin.display(description="Languages")
    def languages(self, obj):
        return ", ".join(t.language for t in obj.translations.all())

    def get_queryset(self, request):
        return super().get_queryset(request).prefetch_related("translations")


# --------------------------------------------------------------------------- FAQ
class FaqCategoryTranslationInline(TranslationInline):
    model = m.FaqCategoryTranslation


class FaqItemInline(admin.StackedInline):
    model = m.FaqItem
    extra = 0
    fields = [("language", "order"), "question", "answer"]


@admin.register(m.FaqCategory)
class FaqCategoryAdmin(admin.ModelAdmin):
    list_display = ["topic_number", "key", "order", "is_published"]
    list_editable = ["order", "is_published"]
    inlines = [FaqCategoryTranslationInline, FaqItemInline]


# --------------------------------------------------------------------------- Videos
class VideoTranslationInline(TranslationInline):
    model = m.VideoTranslation


@admin.register(m.Video)
class VideoAdmin(admin.ModelAdmin):
    list_display = ["preview", "key", "youtube_id", "category", "is_featured", "order", "is_published"]
    list_display_links = ["preview", "key"]
    list_editable = ["is_featured", "order", "is_published"]
    list_filter = ["category", "is_published"]
    search_fields = ["key", "youtube_id", "translations__title"]
    inlines = [VideoTranslationInline]

    @admin.display(description="Thumbnail")
    def preview(self, obj):
        if obj.thumbnail:
            return thumb(obj.thumbnail, 45)
        return format_html('<img src="https://i.ytimg.com/vi/{}/default.jpg" style="height:45px;border-radius:6px" />', obj.youtube_id)


# --------------------------------------------------------------------------- Glossary
class GlossaryTermTranslationInline(TranslationInline):
    model = m.GlossaryTermTranslation


@admin.register(m.GlossaryTerm)
class GlossaryTermAdmin(admin.ModelAdmin):
    list_display = ["slug", "order", "is_published", "languages"]
    list_editable = ["order", "is_published"]
    search_fields = ["slug", "translations__title"]
    inlines = [GlossaryTermTranslationInline]

    @admin.display(description="Languages")
    def languages(self, obj):
        return ", ".join(t.language for t in obj.translations.all())


# --------------------------------------------------------------------------- Photo gallery
class GalleryEventTranslationInline(TranslationInline):
    model = m.GalleryEventTranslation


class GalleryPhotoInline(admin.TabularInline):
    model = m.GalleryPhoto
    extra = 0
    fields = ["preview", "order", "image", "title", "eyebrow", "translations"]
    readonly_fields = ["preview"]

    @admin.display(description="Photo")
    def preview(self, obj):
        return thumb(obj.image)


class GalleryCertificateInline(GalleryPhotoInline):
    model = m.GalleryCertificate


@admin.register(m.GalleryEvent)
class GalleryEventAdmin(admin.ModelAdmin):
    list_display = ["slug", "year", "photo_count", "order", "is_published"]
    list_editable = ["order", "is_published"]
    search_fields = ["slug", "translations__title"]
    inlines = [GalleryEventTranslationInline, GalleryPhotoInline, GalleryCertificateInline]
    fieldsets = [
        (None, {"fields": ["slug", "year", "order", "is_published"]}),
        ("Event video (optional)", {"fields": ["video_youtube_id", "video_url", "video_thumbnail"]}),
    ]

    @admin.display(description="Photos")
    def photo_count(self, obj):
        return obj.photos.count()


# --------------------------------------------------------------------------- Product gallery
class GalleryProductTranslationInline(TranslationInline):
    model = m.GalleryProductTranslation


class GalleryProductViewInline(admin.StackedInline):
    model = m.GalleryProductView
    extra = 0
    fields = [("preview", "order"), "image", ("view_tag", "title"), "description", "translations"]
    readonly_fields = ["preview"]

    @admin.display(description="Photo")
    def preview(self, obj):
        return thumb(obj.image)


@admin.register(m.GalleryProduct)
class GalleryProductAdmin(admin.ModelAdmin):
    list_display = ["card", "key", "category", "order", "is_published"]
    list_display_links = ["card", "key"]
    list_editable = ["order", "is_published"]
    inlines = [GalleryProductTranslationInline, GalleryProductViewInline]

    @admin.display(description="Card")
    def card(self, obj):
        return thumb(obj.card_image, 45)
