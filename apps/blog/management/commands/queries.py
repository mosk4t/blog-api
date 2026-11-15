from datetime import timedelta
from typing import Any

from django.core.management.base import (
    BaseCommand,
    CommandError,
)
from django.db import connection
from django.db.models import Count, Model, QuerySet
from django.test.utils import CaptureQueriesContext
from django.utils import timezone

from apps.auths.models import User
from apps.blog.models import Category, Comment, Post, Tag
from apps.blog.queries import QUERIES


PREVIEW_LIMIT = 5
MUTATING_QUERIES = frozenset(range(40, 45))
SAMPLE_DAYS = 30
SAMPLE_PAGE = 1
SAMPLE_POPULARITY_POSTS = 3
SAMPLE_NEW_TAG = "Django ORM Lab 3"
POST_YEAR_DAYS = 365


def sample_arguments() -> dict[int, dict[str, Any]]:
    now = timezone.localdate()

    latest = (
        Post.objects.order_by("-created_at")
        .values_list("created_at", flat=True)
        .first()
    )

    month = (
        timezone.localtime(latest).date()
        if latest is not None
        else now
    )

    category_slugs = list(
        Category.objects.order_by("name")
        .values_list("slug", flat=True)[:2]
    )

    tag_slugs = list(
        Tag.objects.order_by("name")
        .values_list("slug", flat=True)[:2]
    )

    post_slug = (
        Post.objects.order_by("pk")
        .values_list("slug", flat=True)
        .first()
    )

    first_title = (
        Post.objects.order_by("pk")
        .values_list("title", flat=True)
        .first()
    )

    search_word = (first_title or "Django").split()[0]

    author_email = (
        User.objects.filter(
            posts__status=Post.Status.PUBLISHED
        )
        .order_by("email")
        .values_list("email", flat=True)
        .first()
    )

    first_name = (
        User.objects.order_by("email")
        .values_list("first_name", flat=True)
        .first()
    )

    domain = (
        author_email.rsplit("@", 1)[-1]
        if author_email
        else "example.com"
    )

    category_with_comments = (
        Comment.objects.filter(
            post__category__isnull=False
        )
        .values_list(
            "post__category__slug",
            flat=True,
        )
        .first()
    )

    category_with_posts = (
        Post.objects.filter(
            category__isnull=False
        )
        .values_list(
            "category__slug",
            flat=True,
        )
        .first()
    )

    category_slug = category_with_posts or (
        category_slugs[0]
        if category_slugs
        else "django"
    )

    comment_category_slug = (
        category_with_comments or category_slug
    )

    tag_slug = (
        Post.objects.filter(
            tags__isnull=False
        )
        .values_list("tags__slug", flat=True)
        .first()
        or (
            tag_slugs[0]
            if tag_slugs
            else "tutorial"
        )
    )

    paired_post = (
        Post.objects.annotate(
            tag_count=Count("tags")
        )
        .filter(tag_count__gte=2)
        .order_by("pk")
        .first()
    )

    paired_tags = (
        list(
            paired_post.tags.values_list(
                "slug",
                flat=True,
            )[:2]
        )
        if paired_post is not None
        else [tag_slug, tag_slug]
    )

    target_slug = next(
        (
            slug
            for slug in category_slugs
            if slug != category_slug
        ),
        "python",
    )

    return {
        4: {
            "slug": post_slug or "example-post",
        },
        7: {
            "page": SAMPLE_PAGE,
        },
        8: {
            "word": search_word,
        },
        9: {
            "domain": domain,
        },
        11: {
            "slugs": category_slugs or ["django", "python"],
        },
        12: {
            "year": month.year,
            "month": month.month,
        },
        13: {
            "days": SAMPLE_DAYS,
        },
        14: {
            "start": now - timedelta(days=POST_YEAR_DAYS),
            "end": now,
        },
        15: {
            "email": author_email or "example@example.com",
        },
        16: {
            "tag_slug": tag_slug,
        },
        17: {
            "category_slug": comment_category_slug,
        },
        21: {
            "first_slug": paired_tags[0],
            "second_slug": paired_tags[1],
        },
        22: {
            "text": search_word,
        },
        34: {
            "min_posts": SAMPLE_POPULARITY_POSTS,
        },
        37: {
            "text": first_name or "John",
        },
        40: {
            "name": SAMPLE_NEW_TAG,
        },
        41: {
            "days": SAMPLE_DAYS,
        },
        42: {
            "category_slug": category_slug,
            "tag_slug": tag_slug,
        },
        43: {
            "source_slug": category_slug,
            "target_slug": target_slug,
        },
    }


class Command(BaseCommand):
    help = "Run Django ORM Homework 3 queries"

    def add_arguments(self, parser) -> None:
        parser.add_argument(
            "--number",
            type=int,
            help="Run one query by number",
        )

        parser.add_argument(
            "--sql",
            action="store_true",
            help="Print executed SQL statements",
        )

    def handle(self, *args, **options) -> None:
        number = options["number"]

        if number is not None and number not in QUERIES:
            raise CommandError(
                f"Unknown query number: {number}. "
                "Valid range is 1-50."
            )

        if number is not None:
            numbers = [number]
        else:
            numbers = [
                index
                for index in QUERIES
                if index not in MUTATING_QUERIES
            ]

        argument_map = sample_arguments()

        for query_number in numbers:
            function = QUERIES[query_number]

            try:
                with CaptureQueriesContext(
                    connection
                ) as context:
                    result = function(
                        **argument_map.get(
                            query_number,
                            {},
                        )
                    )

                    annotations = ()

                    if isinstance(result, QuerySet):
                        annotations = tuple(
                            result.query.annotations
                        )

                        result = list(result)

            except Exception as exc:
                raise CommandError(
                    f"Query #{query_number} "
                    f"({function.__name__}) failed: {exc}"
                ) from exc

            query_count = len(context.captured_queries)

            word = (
                "query"
                if query_count == 1
                else "queries"
            )

            self.stdout.write(
                f"#{query_number} "
                f"{function.__name__} - "
                f"{query_count} SQL {word}"
            )

            if options["sql"]:
                for captured in context.captured_queries:
                    self.stdout.write(
                        f"  SQL: {captured['sql']}"
                    )

            if isinstance(result, list):
                for row in result[:PREVIEW_LIMIT]:
                    formatted = self._format_row(
                        row,
                        annotations,
                    )

                    self.stdout.write(
                        f"  {formatted}"
                    )

                self.stdout.write(
                    f"  ({len(result)} rows)"
                )

            else:
                self.stdout.write(
                    f"  {result}"
                )

    @staticmethod
    def _format_row(
        row: Any,
        annotations: tuple[str, ...],
    ) -> str:
        if isinstance(row, Model):
            label = (
                getattr(row, "title", None)
                or getattr(row, "name", None)
                or getattr(row, "email", None)
                or f"{row.__class__.__name__}(pk={row.pk})"
            )

            extras = {
                name: getattr(row, name)
                for name in annotations
            }

            if extras:
                return f"{label} {extras}"

            return str(label)

        return str(row)
