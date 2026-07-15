from rest_framework import serializers

from apps.core.models import Company

from .models import Department, Employee, EmployeeDocument, Position, Reimbursement


def default_company():
    return Company.objects.first()


class _CompanyDefaultMixin(serializers.ModelSerializer):
    company = serializers.PrimaryKeyRelatedField(queryset=Company.objects.all(), required=False)

    def create(self, validated_data):
        validated_data.setdefault("company", default_company())
        return super().create(validated_data)


class DepartmentSerializer(_CompanyDefaultMixin):
    class Meta:
        model = Department
        fields = "__all__"


class PositionSerializer(_CompanyDefaultMixin):
    department_name = serializers.CharField(source="department.name", read_only=True)

    class Meta:
        model = Position
        fields = "__all__"


class EmployeeDocumentSerializer(serializers.ModelSerializer):
    employee_name = serializers.CharField(source="employee.name", read_only=True)

    class Meta:
        model = EmployeeDocument
        fields = "__all__"


class EmployeeSerializer(_CompanyDefaultMixin):
    documents = EmployeeDocumentSerializer(many=True, read_only=True)
    department_name = serializers.CharField(source="department.name", read_only=True)
    position_title = serializers.CharField(source="position.title", read_only=True)

    class Meta:
        model = Employee
        fields = "__all__"


class ReimbursementSerializer(_CompanyDefaultMixin):
    employee_name = serializers.CharField(source="employee.name", read_only=True)
    is_posted = serializers.SerializerMethodField()

    class Meta:
        model = Reimbursement
        fields = "__all__"
        read_only_fields = ["journal_entry"]

    def get_is_posted(self, obj):
        return obj.journal_entry_id is not None
