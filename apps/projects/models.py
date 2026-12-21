from django.conf import settings
from django.db import models
from apps.organizations.models import Organization
class Project(models.Model):
    class Status(models.TextChoices): ACTIVE="ACTIVE","Active"; PAUSED="PAUSED","Paused"; COMPLETED="COMPLETED","Completed"
    organization=models.ForeignKey(Organization,on_delete=models.CASCADE,related_name="projects")
    name=models.CharField(max_length=160); key=models.SlugField(max_length=30)
    description=models.TextField(blank=True); technologies=models.JSONField(default=list,blank=True)
    status=models.CharField(max_length=12,choices=Status.choices,default=Status.ACTIVE)
    members=models.ManyToManyField(settings.AUTH_USER_MODEL,blank=True,related_name="devmemory_projects")
    created_at=models.DateTimeField(auto_now_add=True); updated_at=models.DateTimeField(auto_now=True)
    class Meta: constraints=[models.UniqueConstraint(fields=["organization","key"],name="unique_project_key_per_org")]; ordering=["name"]
    def __str__(self): return f"{self.key}: {self.name}"
