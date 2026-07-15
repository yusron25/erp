from rest_framework import serializers

from apps.core.models import Company

from .models import FuelLog, MaintenanceRecord, Vehicle, VehicleDocument


def default_company():
    return Company.objects.first()


class VehicleDocumentSerializer(serializers.ModelSerializer):
    vehicle_plate = serializers.CharField(source="vehicle.plate_number", read_only=True)

    class Meta:
        model = VehicleDocument
        fields = "__all__"


class VehicleSerializer(serializers.ModelSerializer):
    documents = VehicleDocumentSerializer(many=True, read_only=True)
    assigned_driver_name = serializers.CharField(source="assigned_driver.name", read_only=True)
    company = serializers.PrimaryKeyRelatedField(queryset=Company.objects.all(), required=False)

    class Meta:
        model = Vehicle
        fields = "__all__"

    def create(self, validated_data):
        validated_data.setdefault("company", default_company())
        return super().create(validated_data)


class MaintenanceRecordSerializer(serializers.ModelSerializer):
    vehicle_plate = serializers.CharField(source="vehicle.plate_number", read_only=True)
    vendor_name = serializers.CharField(source="vendor.name", read_only=True)
    is_posted = serializers.SerializerMethodField()
    company = serializers.PrimaryKeyRelatedField(queryset=Company.objects.all(), required=False)

    class Meta:
        model = MaintenanceRecord
        fields = "__all__"
        read_only_fields = ["journal_entry"]

    def get_is_posted(self, obj):
        return obj.journal_entry_id is not None

    def create(self, validated_data):
        validated_data.setdefault("company", default_company())
        return super().create(validated_data)


class FuelLogSerializer(serializers.ModelSerializer):
    vehicle_plate = serializers.CharField(source="vehicle.plate_number", read_only=True)

    class Meta:
        model = FuelLog
        fields = "__all__"
