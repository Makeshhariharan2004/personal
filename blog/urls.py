from django.urls import path
from . import views

urlpatterns = [
    path("", views.post_list, name="post_list"),
    path("register/", views.register_view, name="register"),
    path("login/", views.login_view, name="login"),
    path("logout/", views.logout_view, name="logout"),
    path("posts/create/", views.post_create, name="post_create"),
    path("posts/<int:post_id>/", views.post_detail, name="post_detail"),
    path("dashboard/", views.dashboard_view, name="dashboard"),
    path(
    "posts/<int:post_id>/edit/",
    views.post_edit,
    name="post_edit"
),
path(
    "posts/<int:post_id>/delete/",
    views.post_delete,
    name="post_delete"
),
path(
    "posts/<int:post_id>/comment/",
    views.add_comment,
    name="add_comment"
),
path(
    "posts/<int:post_id>/like/",
    views.toggle_like,
    name="toggle_like"
),

path(
    "notifications/",
    views.notifications_list,
    name="notifications_list"
),

path(
    "notifications/read/<int:notification_id>/",
    views.mark_notification_read,
    name="mark_notification_read"
),

path(
    "notifications/read-all/",
    views.mark_all_notifications_read,
    name="mark_all_notifications_read"
),
path(
    "api/ai-support/",
    views.ai_support,
    name="ai_support"
),
path(
    "api/ai-support/history/",
    views.ai_support_history,
    name="ai_support_history"
),
path(
    "auth/login/<str:provider>/",
    views.social_login,
    name="social_login"
),

path(
    "auth/callback/",
    views.auth0_callback,
    name="auth0_callback"
),
]