import smtplib
import socket

from celery import shared_task
from django.core.mail import send_mail
from django.db import DatabaseError
from django.utils import timezone
from django.utils.html import format_html


@shared_task(
    autoretry_for=(smtplib.SMTPException, socket.timeout, ConnectionError, TimeoutError, OSError),
    retry_backoff=True,
    retry_kwargs={"max_retries": 3},
)
def send_comment_notification(comment_id):

    from .models import Comment

    try:
        comment = Comment.objects.select_related(
            "post__author", "author"
        ).get(id=comment_id)
    except Comment.DoesNotExist:
        return "Comment not found"
    except DatabaseError:
        raise

    owner = comment.post.author
    actor = comment.author

    # Don't notify when the owner comments on their own post
    if owner.id == actor.id:
        return "Self-notification skipped"

    if not owner.email:
        return "Post owner has no email address"

    activity_time = timezone.localtime(
        comment.created_at
    ).strftime("%d-%m-%Y %I:%M %p")

    subject = f"New comment on your blog: {comment.post.title}"

    message = (
        f"Hello {owner.username},\n\n"
        f"{actor.username} commented on your post "
        f"'{comment.post.title}'.\n\n"
        f"Comment: {comment.text}\n"
        f"Date and Time: {activity_time}\n\n"
        "Thank you for using our Blog Platform!"
    )

    html_message = format_html(
        """
        <div style="font-family:Arial;padding:20px;color:#333;">
            <h2>New Comment Notification</h2>
            <p>Hello <strong>{}</strong>,</p>
            <p><strong>{}</strong> commented on your blog post:</p>
            <h3>{}</h3>
            <div style="background:#f4f4f4;padding:15px;border-radius:8px;">
                {}
            </div>
            <p><strong>Date and Time:</strong> {}</p>
            <p>Thank you for using our Blog Platform!</p>
        </div>
        """,
        owner.username,
        actor.username,
        comment.post.title,
        comment.text,
        activity_time,
    )

    send_mail(
        subject,
        message,
        None,
        [owner.email],
        fail_silently=False,
        html_message=html_message,
    )

    return "Comment notification email sent"


@shared_task(
    autoretry_for=(smtplib.SMTPException, socket.timeout, ConnectionError, TimeoutError, OSError),
    retry_backoff=True,
    retry_kwargs={"max_retries": 3},
)
def send_like_notification(like_id):

    from .models import Like

    try:
        like = Like.objects.select_related(
            "post__author", "user"
        ).get(id=like_id)
    except Like.DoesNotExist:
        return "Like not found"
    except DatabaseError:
        raise

    owner = like.post.author
    actor = like.user

    # Don't notify when the owner likes their own post
    if owner.id == actor.id:
        return "Self-notification skipped"

    if not owner.email:
        return "Post owner has no email address"

    activity_time = timezone.localtime(
        like.created_at
    ).strftime("%d-%m-%Y %I:%M %p")

    subject = f"Someone liked your blog: {like.post.title}"

    message = (
        f"Hello {owner.username},\n\n"
        f"{actor.username} liked your blog post "
        f"'{like.post.title}'.\n\n"
        f"Date and Time: {activity_time}\n\n"
        "Thank you for using our Blog Platform!"
    )

    html_message = format_html(
        """
        <div style="font-family:Arial;padding:20px;color:#333;">
            <h2>New Like Notification</h2>
            <p>Hello <strong>{}</strong>,</p>
            <p><strong>{}</strong> liked your blog post:</p>
            <h3>{}</h3>
            <p><strong>Date and Time:</strong> {}</p>
            <p>Thank you for using our Blog Platform!</p>
        </div>
        """,
        owner.username,
        actor.username,
        like.post.title,
        activity_time,
    )

    send_mail(
        subject,
        message,
        None,
        [owner.email],
        fail_silently=False,
        html_message=html_message,
    )

    return "Like notification email sent"