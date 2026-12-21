import numpy as np
import pandas as pd
from django.db.models import Count
from apps.issues.models import Issue

def issue_analytics(user, params=None):
    params=params or {}; qs=Issue.objects.filter(organization__memberships__user=user)
    for field in ("organization","project","status","priority","record_type","assignee"):
        value=params.get(field)
        if value: qs=qs.filter(**{f"{field}_id" if field in ("organization","project","assignee") else field:value})
    if params.get("start"): qs=qs.filter(created_at__date__gte=params["start"])
    if params.get("end"): qs=qs.filter(created_at__date__lte=params["end"])
    rows=list(qs.values("status","priority","record_type","technologies","created_at","resolved_at","assignee__username","project__name"))
    df=pd.DataFrame(rows)
    if df.empty: return {"totals":{"total":0,"open":0,"in_progress":0,"resolved":0,"closed":0,"critical":0,"avg_resolution_hours":None},"by_status":[],"by_priority":[],"by_technology":[],"monthly_trends":[],"by_developer":[]}
    resolved=df[df.resolved_at.notna()].copy()
    durations=(pd.to_datetime(resolved.resolved_at,utc=True)-pd.to_datetime(resolved.created_at,utc=True)).dt.total_seconds()/3600
    avg=float(np.nanmean(durations.to_numpy())) if len(durations) else None
    def counts(col): return [{"name":str(k),"value":int(v)} for k,v in df[col].fillna("Unspecified").value_counts().items()]
    tech=[]
    for values in df.technologies:
        for t in values or []: tech.append(str(t))
    tech_counts=pd.Series(tech,dtype="object").value_counts() if tech else pd.Series(dtype="int64")
    monthly=df.assign(month=pd.to_datetime(df.created_at,utc=True).dt.strftime("%Y-%m")).groupby("month").size().sort_index()
    dev=df.assign(developer=df["assignee__username"].fillna("Unassigned")).groupby("developer").agg(assigned=("developer","size"),resolved=("resolved_at",lambda x:int(x.notna().sum()))).reset_index()
    status=df.status.value_counts()
    return {"totals":{"total":int(len(df)),"open":int(status.get("OPEN",0)),"in_progress":int(status.get("PROGRESS",0)),"resolved":int(status.get("RESOLVED",0)),"closed":int(status.get("CLOSED",0)),"critical":int((df.priority=="CRITICAL").sum()),"avg_resolution_hours":round(avg,2) if avg is not None else None},"by_status":counts("status"),"by_priority":counts("priority"),"by_type":counts("record_type"),"by_technology":[{"name":str(k),"value":int(v)} for k,v in tech_counts.items()],"monthly_trends":[{"month":str(k),"created":int(v)} for k,v in monthly.items()],"by_developer":[{"developer":r.developer,"assigned":int(r.assigned),"resolved":int(r.resolved)} for r in dev.itertuples()]}
