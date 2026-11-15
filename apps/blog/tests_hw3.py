from datetime import timedelta
from io import StringIO

from django.core.management import call_command
from django.core.management.base import CommandError
from django.db import connection
from django.db.models import F, QuerySet
from django.test import TestCase
from django.test.utils import CaptureQueriesContext
from django.utils import timezone

from apps.blog.management.commands.queries import (
    sample_arguments,
)
from apps.blog.models import Category, Comment, Post, Tag
from apps.blog.queries import QUERIES


TEST_USERS = 20
TEST_POSTS = 120
TEST_COMMENTS = 360
READ_ONLY_NUMBERS = tuple(range(1, 40)) + (48, 49, 50)


class HomeworkThreeTests(TestCase):
    @classmethod
    def setUpTestData(cls) -> None:
        call_command(
            "seed",
            users=TEST_USERS,
            posts=TEST_POSTS,
            comments=TEST_COMMENTS,
            stdout=StringIO(),
        )

    def test_realistic_dates(self) -> None:
        """Check generated post and comment timestamps."""
        now = timezone.now()

        self.assertEqual(
            Post.objects.count(),
            TEST_POSTS,
        )

        self.assertEqual(
            Comment.objects.count(),
            TEST_COMMENTS,
        )

        self.assertFalse(
            QUERIES[26]().exists()
        )

        self.assertFalse(
            Post.objects.filter(
                updated_at__lt=F("created_at")
            ).exists()
        )

        self.assertFalse(
            Comment.objects.filter(
                post__status=Post.Status.DRAFT
            ).exists()
        )

        self.assertFalse(
            Post.objects.filter(
                created_at__gt=now
            ).exists()
        )

        self.assertFalse(
            Post.objects.filter(
                created_at__lt=now - timedelta(days=366)
            ).exists()
        )

    def test_read_queries_use_one_sql(self) -> None:
        arguments = sample_arguments()

        for number in READ_ONLY_NUMBERS:
            with self.subTest(number=number):
                with CaptureQueriesContext(
                    connection
                ) as context:
                    result = QUERIES[number](
                        **arguments.get(number, {})
                    )

                    if isinstance(result, QuerySet):
                        list(result)

                self.assertEqual(
                    len(context.captured_queries),
                    1,
                )

    def test_query_optimization(self) -> None:
        limits = (
            (45, 1),
            (46, 2),
            (47, 2),
        )

        for number, limit in limits:
            with self.subTest(number=number):
                with CaptureQueriesContext(
                    connection
                ) as context:
                    QUERIES[number]()

                self.assertGreaterEqual(
                    len(context),
                    1,
                )

                self.assertLessEqual(
                    len(context),
                    limit,
                )

    def test_annotations(self) -> None:
        stats = QUERIES[29]()

        self.assertEqual(
            stats["total"],
            TEST_POSTS,
        )

        for user in QUERIES[36]():
            self.assertEqual(
                user.post_count,
                user.posts.count(),
            )

            self.assertEqual(
                user.comment_count,
                user.comments.count(),
            )

    def test_data_modifications(self) -> None:
        tag, created = QUERIES[40](
            "Additional Homework Three Tag"
        )

        self.assertTrue(created)

        _, created_again = QUERIES[40](
            "Additional Homework Three Tag"
        )

        self.assertFalse(created_again)

        category = Category.objects.first()

        count = Post.objects.filter(
            category=category
        ).count()

        result = QUERIES[42](
            category.slug,
            tag.slug,
        )

        self.assertEqual(result, count)

        other = Category.objects.exclude(
            pk=category.pk
        ).first()

        moved = QUERIES[43](
            category.slug,
            other.slug,
        )

        self.assertEqual(moved, count)

        self.assertFalse(
            Category.objects.filter(
                pk=category.pk
            ).exists()
        )

        inactive_comments = Comment.objects.filter(
            author__is_active=False
        ).count()

        self.assertEqual(
            QUERIES[44](),
            inactive_comments,
        )

        self.assertTrue(
            Tag.objects.filter(pk=tag.pk).exists()
        )

    def test_queries_command(self) -> None:
        output = StringIO()

        call_command(
            "queries",
            number=31,
            stdout=output,
        )

        self.assertIn(
            "categories_with_post_count",
            output.getvalue(),
        )

        output = StringIO()

        call_command(
            "queries",
            number=6,
            sql=True,
            stdout=output,
        )

        self.assertIn(
            "SQL:",
            output.getvalue(),
        )

        with self.assertRaises(CommandError):
            call_command(
                "queries",
                number=51,
                stdout=StringIO(),
            )
