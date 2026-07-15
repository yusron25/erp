from django.urls import path
from rest_framework.routers import DefaultRouter

from . import views

router = DefaultRouter()
router.register("channels", views.NotificationChannelViewSet)
router.register("logs", views.NotificationLogViewSet)

urlpatterns = router.urls + [
    path("events/", views.NotificationEventsView.as_view()),
]
