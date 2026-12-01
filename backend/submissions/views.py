import logging

from django.conf import settings
from django.core.mail import send_mail
from rest_framework import status
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from .serializers import DealerApplicationSerializer, EnquirySerializer

logger = logging.getLogger("submissions")


def client_ip(request) -> str | None:
    forwarded = request.META.get("HTTP_X_FORWARDED_FOR")
    return forwarded.split(",")[0].strip() if forwarded else request.META.get("REMOTE_ADDR")


def notify(subject: str, instance, fields: list[str]) -> None:
    """E-mail the team (NOTIFY_EMAILS) about a new submission; never fails the request."""
    if not settings.NOTIFY_EMAILS:
        return
    lines = []
    for name in fields:
        value = getattr(instance, f"get_{name}_display")() if instance._meta.get_field(name).choices else getattr(instance, name)
        if value:
            lines.append(f"{instance._meta.get_field(name).verbose_name.capitalize()}: {value}")
    try:
        send_mail(subject, "\n".join(lines), settings.DEFAULT_FROM_EMAIL, settings.NOTIFY_EMAILS)
    except Exception:  # noqa: BLE001 — a mail problem must not lose the submission
        logger.exception("Could not send the notification e-mail for %s", instance)


class SubmissionView(APIView):
    """POST a form. Saves it, e-mails the team, and answers 201 {"ok": true}."""

    serializer_class = None
    notify_fields: list[str] = []
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "forms"

    def subject(self, instance) -> str:
        return f"New website submission: {instance}"

    def post(self, request):
        serializer = self.serializer_class(data=request.data)
        if serializer.is_spam():
            return Response({"ok": True}, status=status.HTTP_201_CREATED)  # look normal to the bot, store nothing
        serializer.is_valid(raise_exception=True)
        instance = serializer.save(ip_address=client_ip(request), user_agent=request.META.get("HTTP_USER_AGENT", "")[:300])
        logger.info("Saved %s #%s", instance._meta.verbose_name, instance.pk)
        notify(self.subject(instance), instance, self.notify_fields)
        return Response({"ok": True}, status=status.HTTP_201_CREATED)


class EnquiryView(SubmissionView):
    serializer_class = EnquirySerializer
    notify_fields = ["source", "product", "name", "company", "email", "phone", "message", "locale", "page_url"]

    def subject(self, instance) -> str:
        return f"New {instance.get_source_display().lower()} enquiry from {instance.name}"


class DealerApplicationView(SubmissionView):
    serializer_class = DealerApplicationSerializer
    notify_fields = [
        "distributor_name", "territory", "street_address", "city_state_zip", "country", "phone", "cell", "fax",
        "website", "email", "year_in_business", "locations", "products", "ownership_type", "cin", "gst", "pan", "msme",
    ]

    def subject(self, instance) -> str:
        return f"New dealer application: {instance.distributor_name} ({instance.country})"
