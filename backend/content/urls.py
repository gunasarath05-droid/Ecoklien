from django.urls import path

from .views import view

urlpatterns = [
    path("blog/", view("blog"), name="content-blog"),
    path("faq/", view("faq"), name="content-faq"),
    path("videos/", view("videos"), name="content-videos"),
    path("glossary/", view("glossary"), name="content-glossary"),
    path("photo-gallery/", view("photo_gallery"), name="content-photo-gallery"),
    path("product-gallery/", view("product_gallery"), name="content-product-gallery"),
]
