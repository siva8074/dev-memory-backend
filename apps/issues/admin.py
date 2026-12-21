from django.contrib import admin
from .models import Issue, InvestigationEntry, Comment, Bookmark, AuditLog
admin.site.register([Issue, InvestigationEntry, Comment, Bookmark, AuditLog])
