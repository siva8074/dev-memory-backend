import itertools

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction

from apps.issues.models import AuditLog, Bookmark, Comment, Issue
from apps.issues.services import create_investigation
from apps.organizations.models import Membership, Organization
from apps.projects.models import Project

User = get_user_model()
PASSWORD = "DemoPass123!"
Role = Membership.Role
PStatus = Project.Status
IStatus = Issue.Status

# username, display name, email, is_active
USERS = [
    ("alice", "Alice Kumar", "alice@example.com", True),     # org admin
    ("bob", "Bob Singh", "bob@example.com", True),           # team lead
    ("carol", "Carol Patel", "carol@example.com", True),     # developer, in two orgs
    ("dave", "Dave Iyer", "dave@example.com", True),         # admin of second org
    ("erin", "Erin Shah", "erin@example.com", True),         # no organization membership
    ("frank", "Frank Lee", "frank@example.com", False),      # inactive account
]

# slug -> name
ORGS = {"demo-engineering": "Demo Engineering", "acme-labs": "Acme Labs"}

MEMBERSHIPS = {
    "demo-engineering": [("alice", Role.ADMIN), ("bob", Role.LEAD), ("carol", Role.DEVELOPER)],
    "acme-labs": [("dave", Role.ADMIN), ("carol", Role.DEVELOPER)],
}

# org slug, key, name, description, technologies, status, member usernames
PROJECTS = [
    ("demo-engineering", "API", "Payments API", "REST API for checkout and payments.",
     ["Django", "PostgreSQL", "Redis"], PStatus.ACTIVE, ["alice", "bob", "carol"]),
    ("demo-engineering", "WEB", "Customer Portal", "React frontend for customers.",
     ["React", "Vite"], PStatus.ACTIVE, ["alice", "carol"]),
    ("demo-engineering", "MOBILE", "Mobile App", "Cross-platform mobile client.",
     ["React Native"], PStatus.PAUSED, ["bob", "carol"]),
    ("demo-engineering", "LEGACY", "Legacy Reports", "Retired reporting module.",
     ["Python", "MySQL"], PStatus.COMPLETED, ["alice"]),
    ("demo-engineering", "OPS", "Platform Ops", "", [], PStatus.ACTIVE, []),
    ("acme-labs", "BILLING", "Billing Service", "Invoices and subscriptions.",
     ["Go", "PostgreSQL"], PStatus.ACTIVE, ["dave", "carol"]),
]


def add_issue(org, data, transitions=(), investigations=(), comments=(), bookmarks=()):
    """Create an issue with its history. Skips it if it already exists."""
    if Issue.objects.filter(project=data["project"], title=data["title"]).exists():
        return None
    issue = Issue.objects.create(organization=org, **data)
    AuditLog.objects.create(
        organization=org, actor=data["reporter"], entity_type="issue",
        entity_id=str(issue.pk), action="issue.created", changes={"issue_key": issue.issue_key},
    )
    # Status flow: each save runs the model's resolved_at logic
    for status in transitions:
        issue.status = status
        issue.save()
    for author, approach, result in investigations:
        create_investigation(issue=issue, author=author, approach=approach, result=result)
    for author, body in comments:
        Comment.objects.create(issue=issue, author=author, body=body)
    for user in bookmarks:
        Bookmark.objects.get_or_create(issue=issue, user=user)
    return issue


class Command(BaseCommand):
    help = "Insert demo data covering all record types, statuses, priorities and flows. Safe to re-run."

    @transaction.atomic
    def handle(self, *args, **options):
        # 1. Users
        users = {}
        for username, name, email, active in USERS:
            user, created = User.objects.get_or_create(
                username=username,
                defaults={"email": email, "display_name": name, "is_active": active},
            )
            if created:
                user.set_password(PASSWORD)
                user.save()
            users[username] = user

        # 2. Organizations and memberships
        orgs = {}
        for slug, name in ORGS.items():
            orgs[slug], _ = Organization.objects.get_or_create(slug=slug, defaults={"name": name})
            for username, role in MEMBERSHIPS[slug]:
                Membership.objects.get_or_create(
                    organization=orgs[slug], user=users[username], defaults={"role": role}
                )

        # 3. Projects (one per status, with and without members/description)
        projects = {}
        for slug, key, name, desc, tech, status, members in PROJECTS:
            project, _ = Project.objects.get_or_create(
                organization=orgs[slug], key=key,
                defaults={"name": name, "description": desc, "technologies": tech, "status": status},
            )
            if members:
                project.members.add(*[users[m] for m in members])
            projects[key] = project

        alice, bob, carol, dave = users["alice"], users["bob"], users["carol"], users["dave"]
        org1 = orgs["demo-engineering"]
        org2 = orgs["acme-labs"]
        created = 0

        # 4. Matrix: every record type x every status, priority rotated, all projects used
        project_cycle = ["API", "WEB", "MOBILE", "LEGACY", "OPS"]
        assignee_cycle = [alice, bob, carol, None]          # includes unassigned
        reporter_cycle = [alice, bob, carol]
        priorities = list(Issue.Priority)
        for idx, (rtype, status) in enumerate(itertools.product(Issue.Type, IStatus)):
            done = status in (IStatus.RESOLVED, IStatus.CLOSED)
            data = {
                "project": projects[project_cycle[idx % len(project_cycle)]],
                "title": f"[{rtype.label}] {status.label} sample #{idx + 1}",
                "description": f"Generated scenario: type={rtype.value}, status={status.value}.",
                "record_type": rtype,
                "priority": priorities[idx % len(priorities)],
                "status": status,
                "component": f"component-{idx % 4}",
                "technologies": ["Django"] if idx % 2 else ["React"],
                "tags": [rtype.value.lower(), status.value.lower()],
                "reporter": reporter_cycle[idx % 3],
                "assignee": assignee_cycle[idx % 4],
                "expected_behavior": "Expected behaviour is documented.",
                "actual_behavior": "Observed behaviour is documented." if idx % 2 == 0 else "",
            }
            if done:
                data["root_cause"] = "Root cause identified during investigation."
                data["resolution"] = "Fix applied and deployed."
                data["validation"] = "Verified in staging."
            if rtype == Issue.Type.CONFIG:
                data["environment"] = "staging"
            if add_issue(
                org1, data,
                investigations=[(alice, "Reproduced locally", "Confirmed.")] if idx % 5 == 0 else [],
                comments=[(bob, "Picked up for triage.")] if idx % 4 == 1 else [],
            ):
                created += 1

        # 5. Scenario flows
        # 5a. Full lifecycle OPEN -> PROGRESS -> REVIEW -> RESOLVED, with all text fields and history
        if add_issue(
            org1,
            {
                "project": projects["API"], "title": "Checkout times out under high load",
                "description": "Checkout returns 504 during peak traffic.",
                "record_type": Issue.Type.PRODUCTION, "priority": Issue.Priority.CRITICAL,
                "status": IStatus.OPEN, "component": "checkout",
                "technologies": ["Django", "PostgreSQL"], "tags": ["timeout", "performance"],
                "reporter": alice, "assignee": bob,
                "expected_behavior": "Checkout completes within 2 seconds.",
                "actual_behavior": "Requests exceed the 30 second gateway timeout.",
                "environment": "Production, 3 gunicorn workers",
                "reproduction_steps": "Run a load test with 200 concurrent checkouts.",
                "root_cause": "N+1 query when loading cart items.",
                "resolution": "Added select_related and prefetch_related.",
                "code_changes": "apps/orders/views.py: optimized CartDetailView queryset.",
                "validation": "p95 under 1.2s at 200 concurrent users.",
                "lessons_learned": "Count queries in tests before release.",
                "references": ["https://docs.djangoproject.com/en/5.2/ref/models/querysets/"],
            },
            transitions=[IStatus.PROGRESS, IStatus.REVIEW, IStatus.RESOLVED],
            investigations=[
                (bob, "Enabled SQL logging during load test", "Found one query per cart item."),
                (bob, "Compared query plans", "Missing join on product table."),
            ],
            comments=[(carol, "Can we add a test that counts queries?"), (alice, "Yes, please add it.")],
            bookmarks=[alice, bob, carol],
        ):
            created += 1

        # 5b. Reopen flow: RESOLVED -> OPEN (resolved_at must be cleared)
        if add_issue(
            org1,
            {
                "project": projects["WEB"], "title": "Login button misaligned on Safari",
                "description": "Button overlaps the footer on Safari 17.",
                "record_type": Issue.Type.BUG, "priority": Issue.Priority.MEDIUM,
                "status": IStatus.RESOLVED, "component": "login",
                "technologies": ["React", "CSS"], "tags": ["browser", "css"],
                "reporter": carol, "assignee": carol,
                "root_cause": "Flex container height.", "resolution": "Fixed height.",
            },
            transitions=[IStatus.OPEN],
            comments=[(alice, "Reopened: it breaks again on Safari 18.")],
        ):
            created += 1

        # 5c. Unassigned, minimal fields only (required fields)
        if add_issue(org1, {
            "project": projects["OPS"], "title": "Unowned: rotate staging certificates",
            "description": "Certificates expire in 14 days.",
            "reporter": bob,
        }):
            created += 1

        # 5d. Long text and unicode, many tags and references
        if add_issue(org1, {
            "project": projects["API"], "title": "Refund → 支払い ✔ edge-case: émoji & symbols",
            "description": "Lorem ipsum dolor sit amet. " * 150,
            "record_type": Issue.Type.DEBT, "priority": Issue.Priority.LOW,
            "status": IStatus.CLOSED, "component": "payments",
            "technologies": ["Django", "Celery", "Redis", "PostgreSQL"],
            "tags": [f"tag-{i}" for i in range(12)],
            "reporter": alice, "assignee": carol,
            "resolution": "Closed as won't fix for this release.",
            "references": [
                "https://example.com/a", "https://example.com/b", "https://example.com/c",
            ],
        }):
            created += 1

        # 5e. Legacy project (completed) with a closed task
        if add_issue(org1, {
            "project": projects["LEGACY"], "title": "Export to CSV drops header row",
            "description": "Header row is missing in exported reports.",
            "record_type": Issue.Type.TASK, "priority": Issue.Priority.LOW,
            "status": IStatus.CLOSED, "reporter": alice, "assignee": alice,
            "resolution": "Header row restored.",
        }, bookmarks=[bob]):
            created += 1

        # 5f. Paused project with an open feature
        if add_issue(org1, {
            "project": projects["MOBILE"], "title": "Offline mode for order history",
            "description": "Let users view past orders without a network.",
            "record_type": Issue.Type.FEATURE, "priority": Issue.Priority.HIGH,
            "status": IStatus.OPEN, "reporter": bob, "assignee": carol,
            "expected_behavior": "Cached orders display when offline.",
        }, comments=[(bob, "On hold until the API v2 release.")]):
            created += 1

        # 5g. Second organization, to check multi-tenant isolation
        if add_issue(org2, {
            "project": projects["BILLING"], "title": "Invoice PDF missing tax line",
            "description": "Tax line is absent for EU customers.",
            "record_type": Issue.Type.BUG, "priority": Issue.Priority.HIGH,
            "status": IStatus.PROGRESS, "reporter": dave, "assignee": carol,
            "environment": "production",
        }, investigations=[(carol, "Compared invoices", "Tax rate not passed to template.")]):
            created += 1

        self.stdout.write(self.style.SUCCESS(
            f"Demo data ready. New issues this run: {created}"
        ))
        self.stdout.write(
            f"Totals: {Organization.objects.count()} orgs, {User.objects.count()} users, "
            f"{Project.objects.count()} projects, {Issue.objects.count()} issues, "
            f"{Comment.objects.count()} comments, {Bookmark.objects.count()} bookmarks."
        )
        self.stdout.write(f"Logins (password {PASSWORD}): alice, bob, carol, dave (erin has no org; frank is inactive).")