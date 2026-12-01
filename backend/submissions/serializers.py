from rest_framework import serializers

from .models import DealerApplication, Enquiry

# Hidden field the website renders off-screen: people never fill it in, spam bots usually do.
HONEYPOT = "website_url"


class HoneypotMixin(serializers.Serializer):
    website_url = serializers.CharField(required=False, allow_blank=True, write_only=True)

    def is_spam(self) -> bool:
        return bool(self.initial_data.get(HONEYPOT))

    def validate(self, attrs):
        attrs.pop(HONEYPOT, None)
        return attrs


class EnquirySerializer(HoneypotMixin, serializers.ModelSerializer):
    class Meta:
        model = Enquiry
        fields = ["source", "product", "name", "company", "email", "phone", "message", "locale", "page_url", HONEYPOT]


class DealerApplicationSerializer(HoneypotMixin, serializers.ModelSerializer):
    class Meta:
        model = DealerApplication
        fields = [
            "distributor_name", "territory", "street_address", "city_state_zip", "country",
            "phone", "cell", "fax", "website", "email", "year_in_business", "locations",
            "products", "ownership_type", "cin", "gst", "pan", "msme", "locale", "page_url", HONEYPOT,
        ]
