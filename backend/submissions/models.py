from django.db import models


class Status(models.TextChoices):
    NEW = "new", "New"
    CONTACTED = "contacted", "Contacted"
    CLOSED = "closed", "Closed"


class SubmissionBase(models.Model):
    """Fields every website form submission has."""

    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.NEW, db_index=True)
    internal_notes = models.TextField(blank=True, help_text="Only visible here, for the team's follow-up.")
    locale = models.CharField("Site language", max_length=10, blank=True)
    page_url = models.URLField("Sent from page", max_length=500, blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.CharField(max_length=300, blank=True)

    class Meta:
        abstract = True
        ordering = ["-created_at"]


class Enquiry(SubmissionBase):
    """Enquiry-type forms: Contact page, About page, landing-page Buy now pop-up, product brochure pop-up."""

    class Source(models.TextChoices):
        CONTACT = "contact", "Contact page"
        ABOUT = "about", "About page"
        BUY_NOW = "buy-now", "Buy now (landing page)"
        BROCHURE = "brochure", "Brochure download"
        OTHER = "other", "Other"

    source = models.CharField(max_length=20, choices=Source.choices, default=Source.OTHER, db_index=True)
    product = models.CharField(max_length=200, blank=True, help_text="Product the enquiry / brochure is about.")
    name = models.CharField(max_length=200)
    company = models.CharField(max_length=200, blank=True)
    email = models.EmailField(max_length=254)
    phone = models.CharField(max_length=40, blank=True, help_text="International format, e.g. +6588348223.")
    message = models.TextField(blank=True)

    class Meta(SubmissionBase.Meta):
        verbose_name = "enquiry"
        verbose_name_plural = "enquiries"

    def __str__(self) -> str:
        return f"{self.get_source_display()} — {self.name} <{self.email}>"


class DealerApplication(SubmissionBase):
    """The "Want to Be a Dealer?" form on the Contact page."""

    class Ownership(models.TextChoices):
        PARTNERSHIP_LLP = "partnership-llp", "Partnership / LLP"
        PVT_PUBLIC_LTD = "pvt-public-ltd", "Pvt / Public Ltd"
        SOLE_PROPRIETORSHIP = "sole-proprietorship", "Sole proprietorship"

    distributor_name = models.CharField(max_length=200)
    territory = models.CharField(max_length=200, blank=True)
    street_address = models.CharField(max_length=300)
    city_state_zip = models.CharField("City, state, zip", max_length=200)
    country = models.CharField(max_length=100)
    phone = models.CharField(max_length=40)
    cell = models.CharField(max_length=40, blank=True)
    fax = models.CharField(max_length=40, blank=True)
    website = models.CharField(max_length=300, blank=True)
    email = models.EmailField(max_length=254)
    year_in_business = models.CharField(max_length=20, blank=True)
    locations = models.CharField("Number of locations", max_length=20, blank=True)
    products = models.CharField("Products of interest", max_length=100)
    ownership_type = models.CharField(max_length=40, choices=Ownership.choices)
    cin = models.CharField("CIN / LLP no.", max_length=60)
    gst = models.CharField("GST no.", max_length=60)
    pan = models.CharField("PAN no.", max_length=60)
    msme = models.CharField("MSME no.", max_length=60, blank=True)

    class Meta(SubmissionBase.Meta):
        verbose_name = "dealer application"

    def __str__(self) -> str:
        return f"{self.distributor_name} ({self.country})"
