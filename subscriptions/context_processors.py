
from .utils import get_current_subscription


def subscription_context(request):
    if request.user.is_authenticated:
        subscription = get_current_subscription(request.user)
        return {
            "current_subscription": subscription,
        }

    return {
        "current_subscription": None,
    }
