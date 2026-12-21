from django.utils import timezone

from .models import BillingHistory, SubscriptionPlan


LIMIT_MESSAGE = (
    "You've reached your plan limit. "
    "Kindly upgrade your plan to continue."
)


def get_current_subscription(user):
    """Return the user's current, unexpired subscription record."""
    now = timezone.now()

    return (
        BillingHistory.objects
        .filter(
            user=user,
            status="active",
            start_date__lte=now,
            end_date__gt=now,
        )
        .select_related("plan")
        .order_by("-start_date")
        .first()
    )


def get_user_plan(user):
    """Return the user's current plan, falling back to Basic."""
    subscription = get_current_subscription(user)

    if subscription:
        return subscription.plan

    return SubscriptionPlan.objects.filter(name="basic").first()


def limit_reached(current_count, limit):
    """A blank limit means unlimited access."""
    return limit is not None and current_count >= limit