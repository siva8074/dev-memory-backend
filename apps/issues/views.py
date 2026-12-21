from rest_framework import viewsets,permissions,status
from rest_framework.decorators import action
from rest_framework.response import Response
from django.db.models import Q
from .models import Issue,InvestigationEntry,Comment,Bookmark,AuditLog
from .serializers import IssueSerializer,InvestigationSerializer,CommentSerializer
from .services import create_investigation
class IssueViewSet(viewsets.ModelViewSet):
    serializer_class=IssueSerializer; permission_classes=[permissions.IsAuthenticated]
    filterset_fields=["organization","project","status","priority","record_type","assignee"]; search_fields=["title","description","root_cause","resolution","component"]; ordering_fields=["created_at","updated_at","priority","resolved_at"]
    def get_queryset(self):
        return Issue.objects.filter(organization__memberships__user=self.request.user).filter(Q(project__members=self.request.user)|Q(project__members__isnull=True)).select_related("organization","project","reporter","assignee").prefetch_related("investigations","bookmarks").distinct()
    def perform_create(self,serializer):
        org=serializer.validated_data["organization"]
        if not org.memberships.filter(user=self.request.user).exists(): raise permissions.PermissionDenied("Organization membership required.")
        issue=serializer.save(reporter=self.request.user)
        AuditLog.objects.create(organization=org,actor=self.request.user,entity_type="issue",entity_id=str(issue.pk),action="issue.created",changes={"title":issue.title})
    def perform_update(self,serializer):
        old= self.get_object(); before={"status":old.status,"priority":old.priority,"assignee_id":old.assignee_id}
        issue=serializer.save(); after={"status":issue.status,"priority":issue.priority,"assignee_id":issue.assignee_id}
        changes={k:{"from":before[k],"to":after[k]} for k in before if before[k]!=after[k]}
        if changes: AuditLog.objects.create(organization=issue.organization,actor=self.request.user,entity_type="issue",entity_id=str(issue.pk),action="issue.updated",changes=changes)
    @action(detail=True,methods=["get","post"])
    def investigations(self,request,pk=None):
        issue=self.get_object()
        if request.method=="GET": return Response(InvestigationSerializer(issue.investigations.all(),many=True).data)
        s=InvestigationSerializer(data=request.data); s.is_valid(raise_exception=True)
        item=create_investigation(issue=issue,author=request.user,**s.validated_data); return Response(InvestigationSerializer(item).data,status=201)
    @action(detail=True,methods=["get","post"])
    def comments(self,request,pk=None):
        issue=self.get_object()
        if request.method=="GET": return Response(CommentSerializer(issue.comments.select_related("author"),many=True).data)
        s=CommentSerializer(data=request.data); s.is_valid(raise_exception=True); item=s.save(issue=issue,author=request.user); return Response(CommentSerializer(item).data,status=201)
    @action(detail=True,methods=["post","delete"])
    def bookmark(self,request,pk=None):
        issue=self.get_object()
        if request.method=="POST": Bookmark.objects.get_or_create(issue=issue,user=request.user); return Response({"bookmarked":True})
        Bookmark.objects.filter(issue=issue,user=request.user).delete(); return Response({"bookmarked":False})
