from rest_framework.response import Response
from rest_framework.views import APIView

from .api import Builder


class ContentView(APIView):
    """GET /api/content/<section>/?lang=th — the section's content in the website's data shape."""

    section = ""

    def get(self, request):
        builder = Builder(request, request.query_params.get("lang", "en"))
        return Response(getattr(builder, self.section)())


def view(section: str):
    return type(f"{section.title().replace('_', '')}View", (ContentView,), {"section": section}).as_view()
