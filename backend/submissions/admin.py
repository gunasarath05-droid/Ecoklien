import csv

from django.contrib import admin
from django.http import HttpResponse

from .models import DealerApplication, Enquiry, Status


@admin.action(description="Export selected to CSV")
def export_csv(modeladmin, request, queryset):
    model = queryset.model
    fields = [f for f in model._meta.fields if f.name not in {"ip_address", "user_agent"}]
    response = HttpResponse(content_type="text/csv; charset=utf-8")
    response["Content-Disposition"] = f'attachment; filename="{model._meta.verbose_name_plural.replace(" ", "-")}.csv"'
    response.write("﻿")  # BOM so Excel opens non-English text correctly
    writer = csv.writer(response)
    writer.writerow([f.verbose_name.capitalize() for f in fields])
    for obj in queryset:
        writer.writerow([getattr(obj, f"get_{f.name}_display")() if f.choices else getattr(obj, f.name) for f in fields])
    return response


@admin.action(description="Mark selected as contacted")
def mark_contacted(modeladmin, request, queryset):
    queryset.update(status=Status.CONTACTED)


@admin.action(description="Mark selected as closed")
def mark_closed(modeladmin, request, queryset):
    queryset.update(status=Status.CLOSED)


class SubmissionAdmin(admin.ModelAdmin):
    """Submissions come from the website: read-only except status and notes."""

    actions = [mark_contacted, mark_closed, export_csv]
    date_hierarchy = "created_at"
    list_per_page = 50
    editable = {"status", "internal_notes"}

    def get_readonly_fields(self, request, obj=None):
        return [f.name for f in self.model._meta.fields if f.name not in self.editable]

    def has_add_permission(self, request):
        return False


@admin.register(Enquiry)
class EnquiryAdmin(SubmissionAdmin):
    list_display = ["created_at", "source", "name", "company", "email", "phone", "product", "status"]
    list_filter = ["status", "source", "locale", "created_at"]
    search_fields = ["name", "company", "email", "phone", "message", "product"]
    fieldsets = [
        ("Follow-up", {"fields": ["status", "internal_notes"]}),
        ("Enquiry", {"fields": ["source", "product", "name", "company", "email", "phone", "message"]}),
        ("Details", {"fields": ["created_at", "locale", "page_url", "ip_address", "user_agent"], "classes": ["collapse"]}),
    ]


@admin.register(DealerApplication)
class DealerApplicationAdmin(SubmissionAdmin):
    list_display = ["created_at", "distributor_name", "country", "email", "phone", "products", "status"]
    list_filter = ["status", "country", "products", "ownership_type", "created_at"]
    search_fields = ["distributor_name", "email", "phone", "territory", "country", "cin", "gst", "pan"]
    fieldsets = [
        ("Follow-up", {"fields": ["status", "internal_notes"]}),
        ("Company", {"fields": ["distributor_name", "territory", "ownership_type", "products", "year_in_business", "locations"]}),
        ("Address", {"fields": ["street_address", "city_state_zip", "country"]}),
        ("Contact", {"fields": ["phone", "cell", "fax", "email", "website"]}),
        ("Registration", {"fields": ["cin", "gst", "pan", "msme"]}),
        ("Details", {"fields": ["created_at", "locale", "page_url", "ip_address", "user_agent"], "classes": ["collapse"]}),
    ]
