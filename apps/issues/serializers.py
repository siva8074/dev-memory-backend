from rest_framework import serializers
from .models import Issue,InvestigationEntry,Comment
class InvestigationSerializer(serializers.ModelSerializer):
    author_email=serializers.EmailField(source="author.email",read_only=True)
    class Meta: model=InvestigationEntry; fields=["id","author","author_email","approach","result","created_at"]; read_only_fields=["id","author","created_at"]
class CommentSerializer(serializers.ModelSerializer):
    author_email=serializers.EmailField(source="author.email",read_only=True)
    class Meta: model=Comment; fields=["id","author","author_email","body","created_at"]; read_only_fields=["id","author","created_at"]
class IssueSerializer(serializers.ModelSerializer):
    investigations=InvestigationSerializer(many=True,read_only=True)
    is_bookmarked=serializers.SerializerMethodField()
    class Meta: model=Issue; fields="__all__"; read_only_fields=["id","issue_key","reporter","created_at","updated_at","resolved_at"]
    def get_is_bookmarked(self,obj): return obj.bookmarks.filter(user=self.context["request"].user).exists()
    def validate(self,data):
        project=data.get("project",getattr(self.instance,"project",None)); org=data.get("organization",getattr(self.instance,"organization",None))
        if project and org and project.organization_id != org.id: raise serializers.ValidationError("Project must belong to the selected organization.")
        return data
