from django.contrib import admin
from .models import SubscriptionPlan, BillingHistory


@admin.register(SubscriptionPlan)
class SubscriptionPlanAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "price",
        "max_posts",
        "max_images_per_post",
        "max_likes",
        "max_comments",
        "duration_days",
    )


@admin.register(BillingHistory)
class BillingHistoryAdmin(admin.ModelAdmin):
    list_display = (
        "user",
        "plan",
        "start_date",
        "end_date",
        "status",
        "transaction_id",
    )
    list_filter = ("status", "plan")
    search_fields = ("user__username", "transaction_id")