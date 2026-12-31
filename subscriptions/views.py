
from datetime import timedelta
import logging
import uuid

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import IntegrityError, transaction
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django_ratelimit.decorators import ratelimit

from blog.models import Notification

from .invoice_utils import generate_invoice
from .models import BillingHistory, SubscriptionPlan
from .utils import get_current_subscription

security_logger = logging.getLogger("security")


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
@ratelimit(key="user", rate="10/h", method="POST", block=False)
def upgrade_plan(request, plan_id):
    if request.method != "POST":
        return redirect("subscription_plans")

    if getattr(request, "limited", False):
        security_logger.warning(
            "subscription_upgrade_rate_limited user_id=%s plan_id=%s",
            request.user.id,
            plan_id,
        )
        messages.error(request, "Too many plan changes. Please try again later.")
        return redirect("subscription_plans")

    plan = get_object_or_404(SubscriptionPlan, pk=plan_id)

    # Demo workflow only: this does not collect or process real payment.
    start_date = timezone.now()

    try:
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
                ),
            )
            generate_invoice(billing)

    except (IntegrityError, OSError, ValueError, RuntimeError):
        security_logger.exception(
            "subscription_upgrade_failed user_id=%s plan_id=%s",
            request.user.id,
            plan_id,
        )
        messages.error(
            request,
            "We couldn't activate this plan. Please try again.",
        )
        return redirect("subscription_plans")

    security_logger.info(
        "subscription_upgraded user_id=%s plan_id=%s billing_id=%s",
        request.user.id,
        plan.id,
        billing.id,
    )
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
