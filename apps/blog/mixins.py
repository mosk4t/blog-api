"""Post queryset and  "find the post or answer 404", written once."""

from django.db.models import Count, Q, QuerySet
from rest_framework.exceptions import NotFound
from rest_framework.request import Request

from apps.blog.constants import POST_NOT_FOUND_MESSAGE
from apps.blog.models import Post 


class PostLookupMixin:
    """Builds post querysets and finds one post."""

    @staticmethod
    def published_posts() -> QuerySet[Post]:
        return Post.objects.filter(status=Post.Status.PUBLISHED)

    @staticmethod
    def visible_posts(request: Request) -> QuerySet[Post]:
        """Published posts + the drafts of the current user."""
        published = Q(status=Post.Status.PUBLISHED)
        if request.user.is_authenticated:
            return Post.objects.filter(published | Q(author=request.user))
        return Post.objects.filter(published)

    @staticmethod
    def with_details(queryset: QuerySet[Post]) -> QuerySet[Post]:
        """Author, category, tags and comments_count without N+1."""
        return (
            queryset.select_related("author", "category")
            .prefetch_related("tags")
            .annotate(comments_count=Count("comments"))
        )

    @staticmethod
    def get_post_or_404(queryset: QuerySet[Post], pk: str | int) -> Post:
        post = queryset.filter(pk=pk).first()
        if post is None:
            raise NotFound(POST_NOT_FOUND_MESSAGE)
        return post