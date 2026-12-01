import shutil
import tempfile
from datetime import date

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from . import models as m
from .api import parse_article

# Smallest valid GIF, so ImageFields have a real file.
GIF = b"GIF89a\x01\x00\x01\x00\x80\x00\x00\x00\x00\x00\xff\xff\xff!\xf9\x04\x01\x00\x00\x00\x00,\x00\x00\x00\x00\x01\x00\x01\x00\x00\x02\x02D\x01\x00;"


def image(name="x.gif"):
    return SimpleUploadedFile(name, GIF, content_type="image/gif")


class ArticleParsingTests(TestCase):
    def test_intro_sections_ids_and_paragraphs(self):
        body = "Intro line.\n\n## First part {#first}\n\nPara one\ncontinues.\n\nPara two.\n\n## Second part\n\nLast."
        self.assertEqual(
            parse_article(body),
            {
                "leadParagraph": "Intro line.",
                "sections": [
                    {"id": "first", "title": "First part", "paragraphs": ["Para one continues.", "Para two."]},
                    {"id": "second-part", "title": "Second part", "paragraphs": ["Last."]},
                ],
            },
        )

    def test_duplicate_headings_get_unique_ids(self):
        sections = parse_article("Intro\n\n## Same\n\nA\n\n## Same\n\nB")["sections"]
        self.assertEqual([s["id"] for s in sections], ["same", "same-2"])


TEST_MEDIA = tempfile.mkdtemp(prefix="ecoklien-test-media-")


@override_settings(MEDIA_ROOT=TEST_MEDIA)
class ContentApiTests(TestCase):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(TEST_MEDIA, ignore_errors=True)

    def setUp(self):
        self.client = APIClient()
        post = m.BlogPost.objects.create(slug="hello", published_at=date(2024, 1, 2), cover_image=image())
        m.BlogPostTranslation.objects.create(post=post, language="en", title="Hello", body="Intro\n\n## Part\n\nText", excerpt="Ex")
        m.BlogPostTranslation.objects.create(post=post, language="th", title="สวัสดี", body="")  # Thai title only
        hidden = m.BlogPost.objects.create(slug="hidden", published_at=date(2024, 1, 1), cover_image=image(), is_published=False)
        m.BlogPostTranslation.objects.create(post=hidden, language="en", title="Hidden", body="x")

    def test_blog_in_english(self):
        posts = self.client.get("/api/content/blog/?lang=en").json()
        self.assertEqual([p["slug"] for p in posts], ["hello"])  # unpublished posts are left out
        post = posts[0]
        self.assertEqual(post["title"], "Hello")
        self.assertEqual(post["content"]["sections"][0]["id"], "part")
        self.assertTrue(post["image"].startswith("http://testserver/media/blog/"))

    def test_missing_translation_falls_back_to_english(self):
        post = self.client.get("/api/content/blog/?lang=th").json()[0]
        self.assertEqual(post["title"], "สวัสดี")  # translated
        self.assertEqual(post["excerpt"], "Ex")  # missing → English
        self.assertEqual(post["content"]["leadParagraph"], "Intro")  # empty Thai body → English article

    def test_unknown_language_is_english(self):
        self.assertEqual(self.client.get("/api/content/blog/?lang=xx").json()[0]["title"], "Hello")

    def test_all_sections_answer(self):
        for section in ["faq", "videos", "glossary", "photo-gallery", "product-gallery"]:
            self.assertEqual(self.client.get(f"/api/content/{section}/").status_code, 200, section)

    def test_photo_gallery_child_translations(self):
        event = m.GalleryEvent.objects.create(slug="expo", year="2026", video_youtube_id="abc")
        m.GalleryEventTranslation.objects.create(event=event, language="en", title="Expo", filter_label="Expo", location="City")
        m.GalleryPhoto.objects.create(event=event, image=image(), title="Booth", translations={"es": {"title": "Stand"}})
        en = self.client.get("/api/content/photo-gallery/").json()[0]
        es = self.client.get("/api/content/photo-gallery/?lang=es").json()[0]
        self.assertEqual((en["photos"][0]["title"], es["photos"][0]["title"]), ("Booth", "Stand"))
        self.assertEqual(es["title"], "Expo")  # no Spanish row → English
        self.assertEqual(en["video"]["thumbnail"], "https://i.ytimg.com/vi/abc/hqdefault.jpg")
