from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone


class SubscriptionPlan(models.Model):
    PLAN_CHOICES = [
        ("basic", "Basic"),
        ("premium", "Premium"),
        ("pro", "Pro"),
    ]

    name = models.CharField(
        max_length=20,
        choices=PLAN_CHOICES,
        unique=True
    )
    price = models.DecimalField(max_digits=10, decimal_places=2)

    # None means unlimited.
    max_posts = models.PositiveIntegerField(null=True, blank=True)
    max_images_per_post = models.PositiveIntegerField(null=True, blank=True)
    max_likes = models.PositiveIntegerField(null=True, blank=True)
    max_comments = models.PositiveIntegerField(null=True, blank=True)

    duration_days = models.PositiveIntegerField(default=30)

    def __str__(self):
        return f"{self.get_name_display()} - ₹{self.price}"


class BillingHistory(models.Model):
    STATUS_CHOICES = [
        ("active", "Active"),
        ("expired", "Expired"),
        ("cancelled", "Cancelled"),
    ]

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="billing_history"
    )
    plan = models.ForeignKey(
        SubscriptionPlan,
        on_delete=models.PROTECT,
        related_name="billing_records"
    )
    start_date = models.DateTimeField(default=timezone.now)
    end_date = models.DateTimeField()
    transaction_id = models.CharField(max_length=100, unique=True)
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="active"
    )
    invoice_pdf = models.FileField(
        upload_to="invoices/",
        blank=True,
        null=True
    )
    created_at = models.DateTimeField(auto_now_add=True)

    @property
    def is_current(self):
        now = timezone.now()
        return (
            self.status == "active"
            and self.start_date <= now < self.end_date
        )

    def __str__(self):
        return f"{self.user.username} - {self.plan.name}"