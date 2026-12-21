from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.forms import AuthenticationForm
from .models import (
    Post,
    Comment,
    Like,
    PostImage,
    Notification,
)
from django.views.decorators.http import require_GET
from .forms import RegisterForm, PostForm, CommentForm
from .forms import RegisterForm, PostForm
from .models import Post
from datetime import timedelta
import uuid
from django.db import transaction
from django.utils import timezone
from .tasks import send_comment_notification, send_like_notification
from django.utils import timezone
from subscriptions.models import SubscriptionPlan, BillingHistory
from .models import Post, Comment, Like, PostImage
from django.db.models import Count
from django.db.models.functions import TruncDate
from django.http import JsonResponse
from django.views.decorators.http import require_POST
import json
from .models import ChatLog
from .utils import get_ai_response
from subscriptions.utils import get_user_plan, limit_reached, LIMIT_MESSAGE
import hashlib
import logging

from django.contrib.auth.models import User
from django.db import IntegrityError
from django.conf import settings
from .models import SocialAccount
from .oauth import oauth

def register_view(request):
    if request.method == "POST":
        form = RegisterForm(request.POST)

        if form.is_valid():
            user = form.save()

            basic_plan = SubscriptionPlan.objects.filter(
                name="basic"
            ).first()

            if basic_plan:
                start_date = timezone.now()

                BillingHistory.objects.create(
                    user=user,
                    plan=basic_plan,
                    start_date=start_date,
                    end_date=start_date + timedelta(
                        days=basic_plan.duration_days
                    ),
                    transaction_id=f"BASIC-{uuid.uuid4().hex[:12]}",
                    status="active",
                )

            login(request, user)
            messages.success(
                request,
                "Account created successfully. Your Basic plan is active."
            )
            return redirect("post_list")
    else:
        form = RegisterForm()

    return render(request, "blog/register.html", {"form": form})


def login_view(request):
    if request.method == "POST":
        form = AuthenticationForm(request, data=request.POST)

        if form.is_valid():
            login(request, form.get_user())
            return redirect("post_list")
    else:
        form = AuthenticationForm(request)

    return render(request, "blog/login.html", {"form": form})


@login_required
def logout_view(request):
    if request.method == "POST":
        logout(request)
        messages.success(request, "You have logged out.")
        return redirect("login")

    return redirect("post_list")


def post_list(request):
    posts = Post.objects.select_related("author").all()
    return render(request, "blog/post_list.html", {"posts": posts})



@login_required
def post_create(request):
    plan = get_user_plan(request.user)

    if request.method == "POST":
        form = PostForm(request.POST, request.FILES)

        if form.is_valid():
            post_count = Post.objects.filter(
                author=request.user
            ).count()

            if plan and limit_reached(post_count, plan.max_posts):
                messages.error(request, LIMIT_MESSAGE)
                return redirect("post_create")

            cover_image = request.FILES.get("image")
            extra_images = request.FILES.getlist("extra_images")

            total_images = len(extra_images)
            if cover_image:
             len(extra_images) + (1 if cover_image else 0)

            image_limit = plan.max_images_per_post

            if image_limit is not None and total_images > image_limit:
                messages.error(
                    request,
                    f"Your plan allows {image_limit} image(s) per post. "
                    "Please upgrade your plan to upload more."
                )
                return redirect("post_create")

            post = form.save(commit=False)
            post.author = request.user
            post.save()

            for uploaded_image in extra_images:
                PostImage.objects.create(
                    post=post,
                    image=uploaded_image,
                )

            messages.success(
                request,
                "Blog post published successfully."
            )
            return redirect("post_detail", post_id=post.id)

    else:
        form = PostForm()

    return render(
        request,
        "blog/post_form.html",
        {
            "form": form,
            "plan": plan,
        },
    )

def post_detail(request, post_id):
    post = get_object_or_404(
        Post.objects.select_related("author"),
        pk=post_id
    )
    return render(request, "blog/post_detail.html", {"post": post})

@login_required
def post_edit(request, post_id):
    post = get_object_or_404(Post, pk=post_id)

    if post.author != request.user:
        messages.error(request, "You can only edit your own posts.")
        return redirect("post_detail", post_id=post.id)

    if request.method == "POST":
        form = PostForm(request.POST, request.FILES, instance=post)

        if form.is_valid():
            form.save()
            messages.success(request, "Post updated successfully.")
            return redirect("post_detail", post_id=post.id)
    else:
        form = PostForm(instance=post)

    return render(request, "blog/post_form.html", {
        "form": form,
        "post": post,
        "is_edit": True,
    })


@login_required
def post_delete(request, post_id):
    post = get_object_or_404(Post, pk=post_id)

    if post.author != request.user:
        messages.error(request, "You can only delete your own posts.")
        return redirect("post_detail", post_id=post.id)

    if request.method == "POST":
        post.delete()
        messages.success(request, "Post deleted successfully.")
        return redirect("post_list")

    return render(request, "blog/post_confirm_delete.html", {
        "post": post
    })
@login_required
def add_comment(request, post_id):
    post = get_object_or_404(Post, pk=post_id)

    if request.method == "POST":
        form = CommentForm(request.POST)

        if form.is_valid():
            plan = get_user_plan(request.user)

            comment_count = Comment.objects.filter(
                author=request.user
            ).count()

            if plan and limit_reached(
                comment_count, plan.max_comments
            ):
                messages.error(request, LIMIT_MESSAGE)
                return redirect("post_detail", post_id=post.id)

            comment = form.save(commit=False)
            comment.post = post
            comment.author = request.user
            comment.save()
            if post.author != request.user:
             Notification.objects.create(
            recipient=post.author,
            actor=request.user,
            post=post,
            notification_type="comment",
            message=(
            f"{request.user.username} commented on "
            f"your post '{post.title}'."
        )
    )
# Send notification asynchronously after saving the comment
            transaction.on_commit(
            lambda comment_id=comment.id:
        send_comment_notification.delay(comment_id)
)

        messages.success(
        request, "Comment added successfully.") 
    else:
            messages.error(
                request, "Please enter a valid comment."
            )

    return redirect("post_detail", post_id=post.id)


@login_required
def toggle_like(request, post_id):
    if request.method != "POST":
        return redirect("post_detail", post_id=post_id)

    post = get_object_or_404(Post, pk=post_id)

    existing_like = Like.objects.filter(
        post=post,
        user=request.user
    ).first()

    if existing_like:
        existing_like.delete()
        messages.success(request, "Like removed.")

    else:
        plan = get_user_plan(request.user)

        like_count = Like.objects.filter(
            user=request.user
        ).count()

        if plan and limit_reached(
            like_count, plan.max_likes
        ):
            messages.error(request, LIMIT_MESSAGE)
            return redirect("post_detail", post_id=post.id)

        new_like=Like.objects.create(post=post, user=request.user)
        if post.author != request.user:
         Notification.objects.create(
        recipient=post.author,
        actor=request.user,
        post=post,
        notification_type="like",
        message=(
            f"{request.user.username} liked "
            f"your post '{post.title}'."
        )
    )
        transaction.on_commit(
        lambda like_id=new_like.id:
        send_like_notification.delay(like_id)
)
        messages.success(
            request, "Post liked successfully."
        )

    return redirect("post_detail", post_id=post.id)

@login_required
def dashboard_view(request):

    # 1. Get all posts created by the logged-in user
    user_posts = Post.objects.filter(
        author=request.user
    )

    # 2. Total posts created
    total_posts = user_posts.count()

    # 3. Total comments made by the user
    comments_made = Comment.objects.filter(
        author=request.user
    ).count()

    # 4. Total likes received on the user's posts
    total_likes_received = Like.objects.filter(
        post__author=request.user
    ).count()

    # 5. Total comments received on the user's posts
    total_comments_received = Comment.objects.filter(
        post__author=request.user
    ).count()

    # 6. Get likes and comments for each individual post
    post_stats = list(
        user_posts.annotate(
            likes_count=Count("likes", distinct=True),
            comments_count=Count("comments", distinct=True)
        ).values(
            "id",
            "title",
            "likes_count",
            "comments_count"
        )
        
    )
    today = timezone.localdate()
    start_date = today - timedelta(days=29)

    daily_posts = (
        user_posts
        .filter(
            created_at__date__gte=start_date,
            created_at__date__lte=today
        )
        .annotate(date=TruncDate("created_at"))
        .values("date")
        .annotate(post_count=Count("id"))
        .order_by("date")
    )

    # Convert database results into a dictionary
    activity_data = {
        item["date"].isoformat(): item["post_count"]
        for item in daily_posts
    }

    # Include dates with zero posts as well
    post_activity = []

    for day in range(30):
        current_date = start_date + timedelta(days=day)
        date_string = current_date.isoformat()

        post_activity.append({
            "date": current_date.strftime("%b %d"),
            "count": activity_data.get(date_string, 0)
        })

    

    context = {
        "total_posts": total_posts,
        "comments_made": comments_made,
        "total_likes_received": total_likes_received,
        "total_comments_received": total_comments_received,
        "post_stats": post_stats,
        "post_activity": post_activity,
    }

    return render(
        request,
        "blog/dashboard.html",
        context
    )
@login_required
def notifications_list(request):
    notifications = (
        Notification.objects.filter(
            recipient=request.user
        )
        .select_related("actor", "post")
        [:10]
    )

    data = []

    for notification in notifications:
       data.append({
        "id": notification.id,
        "message": notification.message,
        "type": notification.notification_type,
        "is_read": notification.is_read,
        "created_at": timezone.localtime(
            notification.created_at
        ).strftime(
            "%d-%m-%Y %I:%M %p"
        ),
    })

    unread_count = Notification.objects.filter(
        recipient=request.user,
        is_read=False
    ).count()

    return JsonResponse({
        "notifications": data,
        "unread_count": unread_count,
    })
@login_required
@require_POST
def mark_notification_read(request, notification_id):

    notification = get_object_or_404(
        Notification,
        id=notification_id,
        recipient=request.user
    )

    notification.is_read = True
    notification.save()

    unread_count = Notification.objects.filter(
        recipient=request.user,
        is_read=False
    ).count()

    return JsonResponse({
        "success": True,
        "unread_count": unread_count,
    })

@login_required
@require_POST
def mark_all_notifications_read(request):

    Notification.objects.filter(
        recipient=request.user,
        is_read=False
    ).update(is_read=True)

    return JsonResponse({
        "success": True,
        "unread_count": 0,
    })

@login_required
@require_POST
def ai_support(request):

    try:
        data = json.loads(request.body)
    except (json.JSONDecodeError, UnicodeDecodeError):
        return JsonResponse(
            {"error": "Invalid JSON request."},
            status=400
        )

    if not isinstance(data, dict):
        return JsonResponse(
            {"error": "Invalid request format."},
            status=400
        )

    message = data.get("message")

    if not isinstance(message, str):
        return JsonResponse(
            {"error": "Message must be text."},
            status=400
        )

    message = message.strip()

    if not message:
        return JsonResponse(
            {"error": "Please enter a message."},
            status=400
        )

    if len(message) > 1000:
        return JsonResponse(
            {"error": "Message cannot exceed 1000 characters."},
            status=400
        )

    history = list(
    ChatLog.objects.filter(user=request.user)
    .order_by("-created_at")[:6]
)

    history.reverse()

    ai_response = get_ai_response(message, history=history)     

    ChatLog.objects.create(
        user=request.user,
        question=message,
        response=ai_response
    )

    return JsonResponse({
        "response": ai_response
    })

@login_required
@require_GET
def ai_support_history(request):

    chats = ChatLog.objects.filter(
        user=request.user
    ).order_by("-created_at")[:50]

    chats = reversed(list(chats))

    history = []

    for chat in chats:
        history.append({
            "question": chat.question,
            "response": chat.response,
            "created_at": chat.created_at.isoformat()
                if chat.created_at else None
        })

    return JsonResponse({
        "history": history
    })

logger = logging.getLogger(__name__)


def social_login(request, provider):
    connections = {
        "google": "google-oauth2",
        "facebook": "facebook",
    }

    connection = connections.get(provider)

    if not connection:
        messages.error(request, "Invalid social login provider.")
        return redirect("login")

    if not all([
        settings.AUTH0_DOMAIN,
        settings.AUTH0_CLIENT_ID,
        settings.AUTH0_CLIENT_SECRET,
    ]):
        messages.error(request, "Auth0 configuration is incomplete.")
        return redirect("login")

    auth0 = oauth.create_client("auth0")

    return auth0.authorize_redirect(
        request,
        settings.AUTH0_CALLBACK_URL,
        connection=connection,
    )


def auth0_callback(request):
    try:
        auth0 = oauth.create_client("auth0")

        # Exchange authorization code and validate OIDC identity.
        token = auth0.authorize_access_token(request)

        userinfo = token.get("userinfo")

        if not userinfo:
            raise ValueError("Verified user information is missing.")

        auth0_user_id = userinfo.get("sub")

        if not auth0_user_id:
            raise ValueError("Auth0 identity is missing.")

        provider = auth0_user_id.split("|", 1)[0]

        if provider not in ["google-oauth2", "facebook"]:
            raise ValueError("Unsupported identity provider.")

        # Check whether this social identity already exists.
        social_account = (
            SocialAccount.objects
            .select_related("user")
            .filter(auth0_user_id=auth0_user_id)
            .first()
        )

        if social_account:
            user = social_account.user

        else:
            # Generate a stable, unique username.
            username_hash = hashlib.sha256(
                auth0_user_id.encode("utf-8")
            ).hexdigest()[:20]

            username = f"auth0_{username_hash}"

            email = userinfo.get("email", "")

            if not isinstance(email, str):
                email = ""

            email = email.strip()

            # Create a new local user.
            # Do not automatically link an existing account by email.
            user = User.objects.create_user(
                username=username,
                email=email,
            )

            user.set_unusable_password()
            user.save(update_fields=["password"])

            SocialAccount.objects.create(
                user=user,
                provider=provider,
                auth0_user_id=auth0_user_id,
            )

        # Establish a normal Django session.
        login(
            request,
            user,
            backend="django.contrib.auth.backends.ModelBackend",
        )

        messages.success(request, "Successfully logged in.")

        return redirect("post_list")

    except IntegrityError:
        logger.exception("Social account creation conflict.")
        messages.error(
            request,
            "Unable to complete social login. Please try again."
        )

    except Exception:
        logger.exception("Auth0 authentication failed.")
        messages.error(
            request,
            "Social login failed. Please try again."
        )

    return redirect("login")
