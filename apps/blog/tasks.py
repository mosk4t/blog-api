"""Background tasks of the blog. Celery finds this file by itself."""

from celery import shared_task
from django.conf import settings
from django.core.mail import send_mail

from apps.blog.constants import NEW_COMMENT_MESSAGE, NEW_COMMENT_SUBJECT
from apps.blog.models import Comment

@shared_task
def send_new_comment_email(comment_id: int) -> None:
    """Email the author of the post above a new comment."""
    comment = (
        Comment.objects.select_related("author", "post__author")
        .filter(pk=comment_id)
        .first()
    )
    if comment is None:
        return
    post = comment.post
    send_mail(
        subject=NEW_COMMENT_SUBJECT.format(title=post.title),
        message=NEW_COMMENT_MESSAGE.format(
            author=comment.author.get_full_name(), body=comment.body
        ),
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[post.author.email],
    )