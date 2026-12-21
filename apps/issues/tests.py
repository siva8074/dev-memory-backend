from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient
from apps.organizations.models import Organization,Membership
from apps.projects.models import Project
from apps.issues.models import Issue
class TenantIsolationTests(TestCase):
    def setUp(self):
        User=get_user_model(); self.a=User.objects.create_user(username="a",email="a@example.com",password="StrongPass123!"); self.b=User.objects.create_user(username="b",email="b@example.com",password="StrongPass123!")
        self.org=Organization.objects.create(name="Alpha",slug="alpha"); Membership.objects.create(organization=self.org,user=self.a,role="ADMIN")
        self.project=Project.objects.create(organization=self.org,name="API",key="API")
        Issue.objects.create(organization=self.org,project=self.project,reporter=self.a,title="Connection timeout",description="DB unavailable")
    def test_other_tenant_cannot_read_issue(self):
        client=APIClient(); client.force_authenticate(self.b); response=client.get("/api/v1/issues/"); self.assertEqual(response.status_code,200); self.assertEqual(response.data["count"],0)
    def test_member_can_read_issue(self):
        client=APIClient(); client.force_authenticate(self.a); response=client.get("/api/v1/issues/"); self.assertEqual(response.status_code,200); self.assertEqual(response.data["count"],1)
