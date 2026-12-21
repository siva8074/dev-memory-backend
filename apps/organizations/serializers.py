from rest_framework import serializers
from .models import Organization, Membership
class OrganizationSerializer(serializers.ModelSerializer):
    class Meta: model=Organization; fields=["id","name","slug","created_at"]; read_only_fields=["id","created_at"]
class MembershipSerializer(serializers.ModelSerializer):
    email=serializers.EmailField(source="user.email",read_only=True)
    class Meta: model=Membership; fields=["id","user","email","role","joined_at"]; read_only_fields=["id","joined_at"]
