# ECOKlien website backend (Django)

Backend for the ECOKlien website (`../frontend`, Next.js):

- **Forms** — every enquiry (Contact page, About page, landing-page *Buy now*, product *brochure download*) and every
  dealer application is saved here, can be e-mailed to the team, and is managed in the admin.
- **Media content** — everything under the website's *Media* menu is edited here: **Blog, Product Gallery,
  Photo Gallery, Videos, FAQ, Glossary**, in all seven site languages.

The website keeps working if the backend is unreachable: pages fall back to the content built into the frontend,
and forms show an error asking the visitor to try again or e-mail sales@ecoklien.com.

## Run it locally

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate            # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
copy .env.example .env            # optional locally; required settings for production are listed in it
python manage.py migrate
python manage.py createsuperuser  # your admin login
python manage.py runserver 127.0.0.1:8000
```

- Admin: http://127.0.0.1:8000/admin/
- The website reads the backend address from `frontend/src/components/BaseUrl.js` (`Base_Url`).

### Load the website's current content into the database

The first time (or to reset content to what is built into the frontend):

```bash
node tools/export_frontend_content.cjs ../frontend tools/site-content.json
python manage.py import_site_content tools/site-content.json --public ../frontend/public --replace
```

This copies all blog posts, FAQ, videos, glossary terms, both galleries, every translation and every image
(into `media/`). `--replace` deletes the content currently in the database first; `--only blog faq` limits it
to some sections.

## Editing content in the admin

Each item has its shared settings (slug, images, order, *published* tick box) and a **translation block per
language**. English is required; any language that is missing — or a field left empty — shows the English text.
Changes appear on the website within about a minute.

| Section | How it is edited |
|---|---|
| **Blog** | Cover image (16:9, e.g. 2000×1125), date, filter category, *featured*. Article text is plain text: the first paragraph is the intro, `## Section title` starts a section (`## Title {#my-id}` sets its link id), an empty line separates paragraphs, `[text](https://…)` is a link, `**text**` is bold. |
| **FAQ** | Categories with their title per language, and questions per language (*language* + *order*). |
| **Videos** | YouTube ID (from the link), category, *featured* (the large video at the top). Thumbnail optional — YouTube's is used otherwise. |
| **Glossary** | Card summary, intro, "In simple terms" per language. The term page sections are an advanced JSON field (same structure as `frontend/src/data/glossary.ts`). |
| **Photo Gallery** | Events with photos and certificates (upload, caption, order) and an optional YouTube video/Short. Caption translations: `{"th": {"title": "…"}}`. |
| **Product Gallery** | Products (square card photo, link, category) with their photos ("views"). |

**Forms** (Submissions → Enquiries / Dealer applications) are read-only except *status* (new / contacted / closed)
and internal notes. Use the list filters and the *Export selected to CSV* action.

## API

| Method | URL | |
|---|---|---|
| POST | `/api/forms/enquiries/` | `source` (contact, about, buy-now, brochure), `product`, `name`*, `company`, `email`*, `phone`, `message`, `locale`, `page_url` |
| POST | `/api/forms/dealer-applications/` | the dealer form fields (snake_case) |
| GET | `/api/content/{blog,faq,videos,glossary,photo-gallery,product-gallery}/?lang=th` | content in the exact shape of the frontend's data types |

Forms are rate-limited (`FORMS_RATE_LIMIT`) and have a hidden `website_url` spam trap: submissions that fill it
in are answered normally but not stored.

## Tests

```bash
python manage.py test
```

## Production checklist

1. Set `DJANGO_DEBUG=false`, a new `DJANGO_SECRET_KEY`, `DJANGO_ALLOWED_HOSTS` (e.g. `api.ecoklien.com`),
   `CORS_ALLOWED_ORIGINS` (the website, e.g. `https://ecoklien.com,https://www.ecoklien.com`) and
   `CSRF_TRUSTED_ORIGINS` (the backend's own https address, for the admin login).
2. Use PostgreSQL (`DATABASE_*`) and back up the database and the `media/` folder.
3. Run behind HTTPS with a WSGI server (e.g. gunicorn), `python manage.py collectstatic`, and serve `/static/`
   (and `/media/`, or keep `DJANGO_SERVE_MEDIA=true`).
4. Set `NOTIFY_EMAILS` + `EMAIL_*` to be e-mailed about new submissions.
5. In the frontend, switch `Base_Url` in `src/components/BaseUrl.js` to the backend's https address and rebuild
   (the image settings in `next.config.ts` follow it automatically).
