from django.conf import settings
from django.db import models
class Organization(models.Model):
    name=models.CharField(max_length=160)
    slug=models.SlugField(unique=True)
    created_at=models.DateTimeField(auto_now_add=True)
    def __str__(self): return self.name
class Membership(models.Model):
    class Role(models.TextChoices): ADMIN="ADMIN","Organization Admin"; LEAD="LEAD","Team Lead"; DEVELOPER="DEVELOPER","Developer"
    organization=models.ForeignKey(Organization,on_delete=models.CASCADE,related_name="memberships")
    user=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.CASCADE,related_name="memberships")
    role=models.CharField(max_length=12,choices=Role.choices,default=Role.DEVELOPER)
    joined_at=models.DateTimeField(auto_now_add=True)
    class Meta: constraints=[models.UniqueConstraint(fields=["organization","user"],name="unique_org_member")]
