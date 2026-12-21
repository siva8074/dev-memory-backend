from rest_framework import serializers
from .models import User
class RegisterSerializer(serializers.ModelSerializer):
    password=serializers.CharField(write_only=True,min_length=10)
    class Meta: model=User; fields=["id","username","email","password","display_name"]; read_only_fields=["id"]
    def create(self,validated_data):
        password=validated_data.pop("password")
        return User.objects.create_user(password=password,**validated_data)
