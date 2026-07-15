from rest_framework import serializers

from apps.core.models import Company

from .models import Batch, StockMove, StockOpname, StockOpnameLine, Warehouse


def default_company():
    return Company.objects.first()


class _CompanyDefaultMixin(serializers.ModelSerializer):
    company = serializers.PrimaryKeyRelatedField(queryset=Company.objects.all(), required=False)

    def create(self, validated_data):
        validated_data.setdefault("company", default_company())
        return super().create(validated_data)


class WarehouseSerializer(_CompanyDefaultMixin):
    class Meta:
        model = Warehouse
        fields = "__all__"


class BatchSerializer(_CompanyDefaultMixin):
    product_name = serializers.CharField(source="product.name", read_only=True)
    warehouse_name = serializers.CharField(source="warehouse.name", read_only=True)
    supplier_name = serializers.CharField(source="supplier.name", read_only=True)
    on_hand = serializers.SerializerMethodField()

    class Meta:
        model = Batch
        fields = "__all__"

    def get_on_hand(self, obj):
        from .services import batch_on_hand

        return batch_on_hand(obj)


class StockMoveSerializer(_CompanyDefaultMixin):
    product_name = serializers.SerializerMethodField()
    warehouse_name = serializers.CharField(source="warehouse.name", read_only=True)
    batch_number = serializers.CharField(source="batch.batch_number", read_only=True)

    class Meta:
        model = StockMove
        fields = "__all__"

    def get_product_name(self, obj):
        return obj.product.name


class StockOpnameLineSerializer(serializers.ModelSerializer):
    product_name = serializers.CharField(source="product.name", read_only=True)
    batch_number = serializers.CharField(source="batch.batch_number", read_only=True)
    difference = serializers.DecimalField(max_digits=14, decimal_places=2, read_only=True)

    class Meta:
        model = StockOpnameLine
        fields = [
            "id", "product", "product_name", "batch", "batch_number",
            "system_qty", "counted_qty", "difference",
        ]


class StockOpnameSerializer(_CompanyDefaultMixin):
    lines = StockOpnameLineSerializer(many=True, required=False)
    warehouse_name = serializers.CharField(source="warehouse.name", read_only=True)

    class Meta:
        model = StockOpname
        fields = "__all__"
        read_only_fields = ["status", "number"]

    def validate(self, attrs):
        company = attrs.get("company") or (self.instance.company if self.instance else default_company())
        for ld in attrs.get("lines", []) or []:
            batch = ld.get("batch")
            product = ld.get("product")
            if batch is None:
                continue
            if product is not None and batch.product_id != product.id:
                raise serializers.ValidationError(
                    {"lines": f"Batch '{batch.batch_number}' bukan milik produk {product}."}
                )
            if company is not None and batch.company_id != company.id:
                raise serializers.ValidationError({"lines": "Batch bukan milik perusahaan ini."})
        return attrs

    def _save_lines(self, opname, lines_data):
        for ld in lines_data:
            StockOpnameLine.objects.create(opname=opname, **ld)

    def create(self, validated_data):
        lines = validated_data.pop("lines", [])
        validated_data.setdefault("company", default_company())
        opname = StockOpname.objects.create(**validated_data)
        self._save_lines(opname, lines)
        return opname

    def update(self, instance, validated_data):
        if instance.status != StockOpname.Status.DRAFT:
            raise serializers.ValidationError("Opname terposting tidak dapat diubah.")
        lines = validated_data.pop("lines", None)
        validated_data.pop("company", None)
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()
        if lines is not None:
            instance.lines.all().delete()
            self._save_lines(instance, lines)
        return instance
