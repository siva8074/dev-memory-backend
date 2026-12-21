from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from .services import issue_analytics
class OverviewView(APIView):
    permission_classes=[IsAuthenticated]
    def get(self,request): return Response(issue_analytics(request.user,request.query_params))
