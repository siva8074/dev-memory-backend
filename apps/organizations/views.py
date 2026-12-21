from rest_framework import viewsets, permissions
from rest_framework.decorators import action
from rest_framework.response import Response
from .models import Organization, Membership
from .serializers import OrganizationSerializer, MembershipSerializer
class OrganizationViewSet(viewsets.ModelViewSet):
    serializer_class=OrganizationSerializer
    permission_classes=[permissions.IsAuthenticated]
    def get_queryset(self): return Organization.objects.filter(memberships__user=self.request.user).distinct()
    def perform_create(self,serializer):
        org=serializer.save(); Membership.objects.create(organization=org,user=self.request.user,role=Membership.Role.ADMIN)
    @action(detail=True,methods=["get","post"],url_path="members")
    def members(self,request,pk=None):
        org=self.get_object()
        membership=Membership.objects.filter(organization=org,user=request.user,role=Membership.Role.ADMIN).first()
        if request.method=="GET": return Response(MembershipSerializer(org.memberships.select_related("user"),many=True).data)
        if not membership: return Response({"detail":"Organization admin permission required."},status=403)
        serializer=MembershipSerializer(data=request.data); serializer.is_valid(raise_exception=True); serializer.save(organization=org); return Response(serializer.data,status=201)
