from django.urls import path

from bhaashik.align.web.django import views

urlpatterns = [
    path("review/", views.review_asset),
    path("review/<str:name>", views.review_asset),
    path("", views.bridge_dashboard, name="bhaashik-py-align-bridge-dashboard"),
    path("overview.json", views.bridge_overview, name="bhaashik-py-align-bridge-overview"),
    path("sample-alignment/", views.sample_alignment, name="bhaashik-py-align-sample-alignment"),
    path("corpus-preview/", views.corpus_preview, name="bhaashik-py-align-corpus-preview"),
]

