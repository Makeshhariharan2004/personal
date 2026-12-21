
from django.urls import path
from . import views

urlpatterns = [
    path("", views.plan_list, name="subscription_plans"),
    path("upgrade/<int:plan_id>/", views.upgrade_plan, name="upgrade_plan"),
    path("history/", views.billing_history, name="billing_history"),
    path(
        "invoice/<int:billing_id>/download/",
        views.download_invoice,
        name="download_invoice",
    ),
]
