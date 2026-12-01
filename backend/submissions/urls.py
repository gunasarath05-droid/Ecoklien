from django.urls import path

from .views import DealerApplicationView, EnquiryView

urlpatterns = [
    path("enquiries/", EnquiryView.as_view(), name="enquiry-create"),
    path("dealer-applications/", DealerApplicationView.as_view(), name="dealer-application-create"),
]
