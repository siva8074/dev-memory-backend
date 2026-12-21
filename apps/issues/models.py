from django.conf import settings
from django.db import models
from django.utils import timezone
from apps.organizations.models import Organization
from apps.projects.models import Project
class Issue(models.Model):
    class Type(models.TextChoices): BUG="BUG","Bug"; TASK="TASK","Task"; FEATURE="FEATURE","Feature"; DEBT="DEBT","Technical Debt"; PRODUCTION="PRODUCTION","Production Issue"; PERFORMANCE="PERFORMANCE","Performance Issue"; CONFIG="CONFIG","Configuration Issue"
    class Priority(models.TextChoices): LOW="LOW","Low"; MEDIUM="MEDIUM","Medium"; HIGH="HIGH","High"; CRITICAL="CRITICAL","Critical"
    class Status(models.TextChoices): OPEN="OPEN","Open"; PROGRESS="PROGRESS","In Progress"; REVIEW="REVIEW","Under Review"; RESOLVED="RESOLVED","Resolved"; CLOSED="CLOSED","Closed"
    organization=models.ForeignKey(Organization,on_delete=models.CASCADE,related_name="issues")
    project=models.ForeignKey(Project,on_delete=models.PROTECT,related_name="issues")
    issue_key=models.CharField(max_length=32,unique=True,blank=True)
    title=models.CharField(max_length=220); description=models.TextField()
    record_type=models.CharField(max_length=16,choices=Type.choices,default=Type.BUG)
    priority=models.CharField(max_length=10,choices=Priority.choices,default=Priority.MEDIUM)
    status=models.CharField(max_length=12,choices=Status.choices,default=Status.OPEN)
    component=models.CharField(max_length=120,blank=True); technologies=models.JSONField(default=list,blank=True); tags=models.JSONField(default=list,blank=True)
    reporter=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT,related_name="reported_issues")
    assignee=models.ForeignKey(settings.AUTH_USER_MODEL,null=True,blank=True,on_delete=models.SET_NULL,related_name="assigned_issues")
    expected_behavior=models.TextField(blank=True); actual_behavior=models.TextField(blank=True); environment=models.TextField(blank=True); reproduction_steps=models.TextField(blank=True)
    root_cause=models.TextField(blank=True); resolution=models.TextField(blank=True); code_changes=models.TextField(blank=True); validation=models.TextField(blank=True); lessons_learned=models.TextField(blank=True); references=models.JSONField(default=list,blank=True)
    created_at=models.DateTimeField(auto_now_add=True); updated_at=models.DateTimeField(auto_now=True); resolved_at=models.DateTimeField(null=True,blank=True)
    class Meta: ordering=["-updated_at"]; indexes=[models.Index(fields=["organization","status","priority"]),models.Index(fields=["project","created_at"])]
    def save(self,*args,**kwargs):
        if self.status in [self.Status.RESOLVED,self.Status.CLOSED] and not self.resolved_at: self.resolved_at=timezone.now()
        if self.status not in [self.Status.RESOLVED,self.Status.CLOSED]: self.resolved_at=None
        super().save(*args,**kwargs)
        if not self.issue_key:
            self.issue_key=f"{self.project.key.upper()}-{self.pk}"
            super().save(update_fields=["issue_key"])
class InvestigationEntry(models.Model):
    issue=models.ForeignKey(Issue,on_delete=models.CASCADE,related_name="investigations")
    author=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT)
    approach=models.TextField(); result=models.TextField(); created_at=models.DateTimeField(auto_now_add=True)
    class Meta: ordering=["created_at"]
class Comment(models.Model):
    issue=models.ForeignKey(Issue,on_delete=models.CASCADE,related_name="comments")
    author=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT)
    body=models.TextField(); created_at=models.DateTimeField(auto_now_add=True)
class Bookmark(models.Model):
    issue=models.ForeignKey(Issue,on_delete=models.CASCADE,related_name="bookmarks")
    user=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.CASCADE)
    created_at=models.DateTimeField(auto_now_add=True)
    class Meta: constraints=[models.UniqueConstraint(fields=["issue","user"],name="unique_issue_bookmark")]
class AuditLog(models.Model):
    organization=models.ForeignKey(Organization,on_delete=models.CASCADE)
    actor=models.ForeignKey(settings.AUTH_USER_MODEL,null=True,on_delete=models.SET_NULL)
    entity_type=models.CharField(max_length=60); entity_id=models.CharField(max_length=64); action=models.CharField(max_length=80); changes=models.JSONField(default=dict); created_at=models.DateTimeField(auto_now_add=True)
    class Meta: ordering=["-created_at"]
