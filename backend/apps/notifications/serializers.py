from rest_framework import serializers

from apps.core.models import Company

from .models import NotificationChannel, NotificationLog


class NotificationChannelSerializer(serializers.ModelSerializer):
    company = serializers.PrimaryKeyRelatedField(queryset=Company.objects.all(), required=False)

    class Meta:
        model = NotificationChannel
        fields = "__all__"

    def create(self, validated_data):
        validated_data.setdefault("company", Company.objects.first())
        return super().create(validated_data)


class NotificationLogSerializer(serializers.ModelSerializer):
    channel_name = serializers.CharField(source="channel.name", read_only=True)

    class Meta:
        model = NotificationLog
        fields = ["id", "channel", "channel_name", "event", "title", "status", "detail", "created_at"]
