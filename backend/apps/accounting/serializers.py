from decimal import Decimal

from rest_framework import serializers

from apps.core.models import Company

from .models import Account, BankAccount, JournalEntry, JournalLine, Reconciliation


def default_company():
    return Company.objects.first()


class AccountSerializer(serializers.ModelSerializer):
    parent_name = serializers.CharField(source="parent.name", read_only=True)
    # default= diperlukan agar UniqueTogetherValidator (company, code) tidak menganggap wajib.
    company = serializers.PrimaryKeyRelatedField(
        queryset=Company.objects.all(), required=False, default=default_company
    )

    class Meta:
        model = Account
        fields = "__all__"


class JournalLineSerializer(serializers.ModelSerializer):
    account_code = serializers.CharField(source="account.code", read_only=True)
    account_name = serializers.CharField(source="account.name", read_only=True)
    partner_name = serializers.CharField(source="partner.name", read_only=True)

    class Meta:
        model = JournalLine
        fields = [
            "id", "account", "account_code", "account_name",
            "partner", "partner_name", "description", "debit", "credit",
        ]


class JournalEntrySerializer(serializers.ModelSerializer):
    lines = JournalLineSerializer(many=True)
    company = serializers.PrimaryKeyRelatedField(
        queryset=Company.objects.all(), required=False
    )
    total_debit = serializers.SerializerMethodField()
    total_credit = serializers.SerializerMethodField()
    is_balanced = serializers.SerializerMethodField()

    class Meta:
        model = JournalEntry
        fields = "__all__"
        read_only_fields = ["is_posted", "posted_at"]

    def get_total_debit(self, obj):
        return sum((line.debit for line in obj.lines.all()), Decimal("0"))

    def get_total_credit(self, obj):
        return sum((line.credit for line in obj.lines.all()), Decimal("0"))

    def get_is_balanced(self, obj):
        return self.get_total_debit(obj) == self.get_total_credit(obj)

    def validate(self, attrs):
        lines = attrs.get("lines")
        if lines:
            td = sum((ln.get("debit") or Decimal("0")) for ln in lines)
            tc = sum((ln.get("credit") or Decimal("0")) for ln in lines)
            if td != tc:
                raise serializers.ValidationError(
                    "Total debit dan kredit harus sama (jurnal harus balance)."
                )
        return attrs

    def create(self, validated_data):
        lines = validated_data.pop("lines", [])
        validated_data.setdefault("company", default_company())
        entry = JournalEntry.objects.create(**validated_data)
        for line in lines:
            JournalLine.objects.create(entry=entry, **line)
        return entry

    def update(self, instance, validated_data):
        if instance.is_posted:
            raise serializers.ValidationError(
                "Jurnal yang sudah diposting tidak dapat diubah. Batalkan posting dulu."
            )
        lines = validated_data.pop("lines", None)
        validated_data.pop("company", None)
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()
        if lines is not None:
            instance.lines.all().delete()
            for line in lines:
                JournalLine.objects.create(entry=instance, **line)
        return instance


class BankAccountSerializer(serializers.ModelSerializer):
    account_name = serializers.CharField(source="account.name", read_only=True)

    class Meta:
        model = BankAccount
        fields = "__all__"


class ReconciliationSerializer(serializers.ModelSerializer):
    bank_account_name = serializers.CharField(source="bank_account.name", read_only=True)

    class Meta:
        model = Reconciliation
        fields = "__all__"
