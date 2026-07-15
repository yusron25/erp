from django.urls import path

from .views import CustomReportMetaView, CustomReportView

urlpatterns = [
    path("custom/meta/", CustomReportMetaView.as_view()),
    path("custom/", CustomReportView.as_view()),
]
