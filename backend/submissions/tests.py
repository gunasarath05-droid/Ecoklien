from django.core import mail
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from .models import DealerApplication, Enquiry

ENQUIRY = {"source": "brochure", "product": "hospital-effluent-treatment-systems", "name": "Test", "email": "t@example.com", "phone": "+6588348223"}
DEALER = {
    "distributor_name": "Acme", "street_address": "1 Road", "city_state_zip": "Chennai", "country": "India",
    "phone": "+919876543210", "email": "a@acme.com", "products": "all", "ownership_type": "pvt-public-ltd",
    "cin": "C1", "gst": "G1", "pan": "P1",
}


@override_settings(NOTIFY_EMAILS=["sales@example.com"], EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
class FormApiTests(TestCase):
    def setUp(self):
        self.client = APIClient()

    def test_enquiry_is_saved_and_team_notified(self):
        res = self.client.post("/api/forms/enquiries/", ENQUIRY, format="json")
        self.assertEqual(res.status_code, 201)
        enquiry = Enquiry.objects.get()
        self.assertEqual((enquiry.source, enquiry.phone), ("brochure", "+6588348223"))
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn("brochure", mail.outbox[0].subject.lower())

    def test_invalid_email_is_rejected(self):
        res = self.client.post("/api/forms/enquiries/", {**ENQUIRY, "email": "nope"}, format="json")
        self.assertEqual(res.status_code, 400)
        self.assertIn("email", res.json())
        self.assertFalse(Enquiry.objects.exists())

    def test_honeypot_looks_ok_but_stores_nothing(self):
        res = self.client.post("/api/forms/enquiries/", {**ENQUIRY, "website_url": "http://spam"}, format="json")
        self.assertEqual(res.status_code, 201)
        self.assertFalse(Enquiry.objects.exists())
        self.assertEqual(len(mail.outbox), 0)

    def test_dealer_application_is_saved(self):
        res = self.client.post("/api/forms/dealer-applications/", DEALER, format="json")
        self.assertEqual(res.status_code, 201)
        self.assertEqual(DealerApplication.objects.get().distributor_name, "Acme")

    def test_dealer_application_requires_registration_numbers(self):
        res = self.client.post("/api/forms/dealer-applications/", {**DEALER, "gst": ""}, format="json")
        self.assertEqual(res.status_code, 400)
