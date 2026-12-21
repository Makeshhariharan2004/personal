
from datetime import timedelta
import uuid

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from blog.models import Notification
from .models import SubscriptionPlan, BillingHistory
from .invoice_utils import generate_invoice
from .utils import get_current_subscription


@login_required
def plan_list(request):
    plans = SubscriptionPlan.objects.all().order_by("price")
    current_subscription = get_current_subscription(request.user)

    return render(
        request,
        "subscriptions/plans.html",
        {
            "plans": plans,
            "current_subscription": current_subscription,
        },
    )


@login_required
def upgrade_plan(request, plan_id):
    if request.method != "POST":
        return redirect("subscription_plans")

    plan = get_object_or_404(SubscriptionPlan, pk=plan_id)

    # Demo workflow only: this does not collect or process real payment.
    start_date = timezone.now()

    try:
        from django.db import transaction

        with transaction.atomic():
            # End any previous active subscription before activating another.
            BillingHistory.objects.filter(
                user=request.user,
                status="active",
            ).update(status="cancelled")

            billing = BillingHistory.objects.create(
                user=request.user,
                plan=plan,
                start_date=start_date,
                end_date=start_date + timedelta(days=plan.duration_days),
                transaction_id=f"DEMO-{uuid.uuid4().hex[:16].upper()}",
                status="active",
            )
            Notification.objects.create(
              recipient=request.user,
              notification_type="subscription",
              message=(
              f"Your {plan.get_name_display()} subscription "
              f"has been activated successfully."
    )
)
            generate_invoice(billing)

    except Exception:
        messages.error(
            request,
            "We couldn't activate this plan. Please try again.",
        )
        return redirect("subscription_plans")

    messages.success(
        request,
        f"{plan.get_name_display()} plan activated in demo mode. "
        "Your invoice is ready.",
    )
    return redirect("billing_history")


@login_required
def billing_history(request):
    records = (
        BillingHistory.objects
        .filter(user=request.user)
        .select_related("plan")
        .order_by("-created_at")
    )

    return render(
        request,
        "subscriptions/billing_history.html",
        {"records": records},
    )


@login_required
def download_invoice(request, billing_id):
    billing = get_object_or_404(
        BillingHistory,
        pk=billing_id,
        user=request.user,
    )

    if not billing.invoice_pdf:
        raise Http404("Invoice not found.")

    return FileResponse(
        billing.invoice_pdf.open("rb"),
        as_attachment=True,
        filename=billing.invoice_pdf.name.split("/")[-1],
        content_type="application/pdf",
    )
