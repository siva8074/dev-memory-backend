from rest_framework import viewsets,permissions
from .models import Project
from .serializers import ProjectSerializer
class ProjectViewSet(viewsets.ModelViewSet):
    serializer_class=ProjectSerializer; permission_classes=[permissions.IsAuthenticated]
    filterset_fields=["organization","status"]; search_fields=["name","key","description"]; ordering_fields=["created_at","name"]
    def get_queryset(self): return Project.objects.filter(organization__memberships__user=self.request.user).distinct().prefetch_related("members")
    def perform_create(self,serializer):
        org=serializer.validated_data["organization"]
        if not org.memberships.filter(user=self.request.user).exists(): raise permissions.PermissionDenied("Organization membership required.")
        serializer.save()
