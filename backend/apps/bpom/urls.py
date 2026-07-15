from django.urls import path

from . import views

urlpatterns = [
    path("preview/", views.BpomPreviewView.as_view()),
    path("download/", views.BpomDownloadView.as_view()),
]
