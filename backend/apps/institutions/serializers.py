from django.db import transaction
from rest_framework import serializers

from .models import Department, Institution, InstitutionDomain


class InstitutionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Institution
        fields = ["id", "name", "short_name", "city", "state"]


class DepartmentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Department
        fields = ["id", "name"]


class DomainListField(serializers.ListField):
    """A list of domain names, stored as InstitutionDomain rows."""

    child = serializers.RegexField(r"^([a-z0-9-]+\.)+[a-z]{2,}$", max_length=120)

    def to_representation(self, manager):
        return sorted(d.domain for d in manager.all())


class AdminInstitutionSerializer(serializers.ModelSerializer):
    domains = DomainListField(required=False)
    student_count = serializers.IntegerField(read_only=True, default=0)

    class Meta:
        model = Institution
        fields = [
            "id",
            "name",
            "short_name",
            "city",
            "state",
            "website",
            "is_active",
            "domains",
            "student_count",
        ]

    def validate_domains(self, domains):
        domains = sorted(set(domains))
        taken = InstitutionDomain.objects.filter(domain__in=domains)
        if self.instance:
            taken = taken.exclude(institution=self.instance)
        if taken.exists():
            raise serializers.ValidationError(f"{taken.first().domain} already belongs to another college.")
        return domains

    @transaction.atomic
    def _save(self, instance, validated_data):
        domains = validated_data.pop("domains", None)
        for name, value in validated_data.items():
            setattr(instance, name, value)
        instance.save()
        if domains is not None:
            instance.domains.exclude(domain__in=domains).delete()
            existing = set(instance.domains.values_list("domain", flat=True))
            InstitutionDomain.objects.bulk_create(
                InstitutionDomain(institution=instance, domain=d) for d in domains if d not in existing
            )
        return instance

    def create(self, validated_data):
        return self._save(Institution(), validated_data)

    def update(self, instance, validated_data):
        return self._save(instance, validated_data)
