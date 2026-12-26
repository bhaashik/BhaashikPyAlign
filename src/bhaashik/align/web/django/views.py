from __future__ import annotations

from django.http import JsonResponse
from django.shortcuts import render

from bhaashik.align.web.django.payloads import (
    build_bridge_home_payload,
    build_bridge_page_context,
    build_corpus_preview_payload,
    build_sample_alignment_payload,
)


def bridge_dashboard(request):
    return render(
        request,
        "bhaashik/align/web/django/dashboard.html",
        build_bridge_page_context(),
    )


def bridge_overview(request):
    return JsonResponse(build_bridge_home_payload())


def sample_alignment(request):
    return JsonResponse(build_sample_alignment_payload())


def corpus_preview(request):
    return JsonResponse(build_corpus_preview_payload())



def review_asset(request, name="index.html"):
    from django.http import Http404, HttpResponse
    from bhaashik.align.review import asset

    try:
        data, mime = asset(name)
    except KeyError:
        raise Http404 from None
    return HttpResponse(data, content_type=mime)
