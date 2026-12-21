from django.db import transaction
from .models import AuditLog, InvestigationEntry
@transaction.atomic
def create_investigation(*,issue,author,approach,result):
    entry=InvestigationEntry.objects.create(issue=issue,author=author,approach=approach,result=result)
    AuditLog.objects.create(organization=issue.organization,actor=author,entity_type="issue",entity_id=str(issue.pk),action="investigation.added",changes={"investigation_id":entry.pk})
    return entry
