from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Sum, Avg
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from .decorators import coordinator_required
from .forms import ContributionForm, EventForm
from .models import Contribution, Event, Signup

def home(request):
    return render(request, "hub/home.html")

@login_required
def dashboard(request):
    # Volunteer dashboard: your upcoming events + your contribution summary
    upcoming = Event.objects.filter(date__gte=timezone.now()).order_by("date")[:5]
    my_hours = (Contribution.objects
                .filter(user=request.user, status="APPROVED")
                .aggregate(total=Sum("hours"))["total"] or 0)
    pending = Contribution.objects.filter(user=request.user, status="PENDING")[:5]
    return render(request, "hub/dashboard.html", {
        "upcoming": upcoming,
        "my_hours": my_hours,
        "pending": pending,
    })

@login_required
def events_list(request):
    events = Event.objects.filter(date__gte=timezone.now()).order_by("date")
    return render(request, "hub/events_list.html", {"events": events})

@login_required
def event_detail(request, pk):
    event = get_object_or_404(Event, pk=pk)
    signed = Signup.objects.filter(user=request.user, event=event, status="CONFIRMED").exists()
    current_count = event.signups.filter(status="CONFIRMED").count()
    remaining = max(0, event.capacity - current_count)
    return render(request, "hub/event_detail.html", {
        "event": event, "signed": signed, "remaining": remaining
    })

@login_required
def event_signup(request, pk):
    event = get_object_or_404(Event, pk=pk)
    if event.signups.filter(user=request.user, status="CONFIRMED").exists():
        messages.info(request, "You are already signed up.")
        return redirect("hub:event_detail", pk=pk)
    if event.capacity and event.signups.filter(status="CONFIRMED").count() >= event.capacity:
        messages.error(request, "This event is full.")
        return redirect("hub:event_detail", pk=pk)
    Signup.objects.create(user=request.user, event=event, status="CONFIRMED")
    messages.success(request, "Signed up successfully!")
    return redirect("hub:event_detail", pk=pk)

@login_required
@coordinator_required
def event_create(request):
    if request.method == "POST":
        form = EventForm(request.POST)
        if form.is_valid():
            ev = form.save(commit=False)
            ev.created_by = request.user
            ev.save()
            messages.success(request, "Event created.")
            return redirect("hub:event_detail", pk=ev.pk)
    else:
        form = EventForm()
    return render(request, "hub/event_create.html", {"form": form})

@login_required
def signup_list(request):
    # Your signups
    signups = Signup.objects.filter(user=request.user, status="CONFIRMED").select_related("event").order_by("event__date")
    return render(request, "hub/signup_list.html", {"signups": signups})

@login_required
def contribution_create(request):
    if request.method == "POST":
        form = ContributionForm(request.POST)
        if form.is_valid():
            contrib = form.save(commit=False)
            contrib.user = request.user
            contrib.status = "PENDING"
            contrib.save()
            messages.success(request, "Contribution submitted for approval.")
            return redirect("hub:dashboard")
    else:
        form = ContributionForm()
    return render(request, "hub/contribution_create.html", {"form": form})

@login_required
@coordinator_required
def approvals_list(request):
    # Pending contributions (optionally, filter by coordinator's department if set)
    from .models import Department  # for type reference only
    qs = Contribution.objects.filter(status="PENDING")
    dept = getattr(request.user.profile, "department", None)
    if dept:
        qs = qs.filter(department=dept)
    pending = qs.select_related("user", "event", "department")
    return render(request, "hub/approvals_list.html", {"pending": pending})

@login_required
@coordinator_required
def approval_detail(request, pk):
    contrib = get_object_or_404(Contribution, pk=pk, status="PENDING")
    return render(request, "hub/approval_detail.html", {"contrib": contrib})

@login_required
@coordinator_required
def approval_approve(request, pk):
    contrib = get_object_or_404(Contribution, pk=pk, status="PENDING")
    contrib.status = "APPROVED"
    contrib.approved_by = request.user
    contrib.approved_at = timezone.now()
    contrib.save()
    messages.success(request, "Contribution approved.")
    return redirect("hub:approvals_list")

@login_required
@coordinator_required
def approval_reject(request, pk):
    contrib = get_object_or_404(Contribution, pk=pk, status="PENDING")
    contrib.status = "REJECTED"
    contrib.approved_by = request.user
    contrib.approved_at = timezone.now()
    contrib.save()
    messages.warning(request, "Contribution rejected.")
    return redirect("hub:approvals_list")

@login_required
def reports(request):
    # Totals per user (approved)
    totals = (Contribution.objects.filter(status="APPROVED")
              .values("user__username").annotate(hours=Sum("hours")).order_by("-hours")[:10])

    # Average hours across departments
    dept_avgs = (Contribution.objects.filter(status="APPROVED")
                 .values("department__name").annotate(avg=Avg("hours")).order_by("-avg"))

    # Department totals
    dept_totals = (Contribution.objects.filter(status="APPROVED")
                   .values("department__name").annotate(hours=Sum("hours")).order_by("-hours"))

    # Prepare series for Chart.js
    rank_labels = [t["user__username"] for t in totals]
    rank_data = [float(t["hours"]) for t in totals]

    dept_labels = [d["department__name"] for d in dept_totals]
    dept_data = [float(d["hours"]) for d in dept_totals]

    avg_labels = [a["department__name"] for a in dept_avgs]
    avg_data = [float(a["avg"]) for a in dept_avgs]

    return render(request, "hub/reports.html", {
        "rank_labels": rank_labels,
        "rank_data": rank_data,
        "dept_labels": dept_labels,
        "dept_data": dept_data,
        "avg_labels": avg_labels,
        "avg_data": avg_data,
    })
