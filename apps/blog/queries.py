from datetime import date, timedelta
from typing import Any

from django.db.models import (
    Avg,
    Case,
    CharField,
    Count,
    Exists,
    F,
    Max,
    Min,
    OuterRef,
    Prefetch,
    Q,
    QuerySet,
    Subquery,
    Value,
    When,
)
from django.db.models.functions import (
    Coalesce,
    Concat,
    TruncMonth,
)
from django.utils import timezone
from django.utils.text import slugify

from apps.auths.models import User
from apps.blog.models import Category, Comment, Post, Tag

NEWEST_POSTS_COUNT = 5
PAGE_SIZE = 10
EDIT_THRESHOLD = timedelta(hours=1)
UNCATEGORIZED = "Uncategorized"
HOT_COMMENTS = 10
NORMAL_COMMENTS = 3
ROUND_DIGITS = 2
FEED_SIZE = 50
RECENT_POSTS_SIZE = 20


# lvl 1

def categories_by_name() -> QuerySet[Category]:
    """Return categories sorted by name."""
    return Category.objects.order_by("name")


def published_posts() -> QuerySet[Post]:
    """Return published posts, newest first."""
    return Post.objects.filter(
        status=Post.Status.PUBLISHED
    ).order_by("-created_at", "-pk")


def newest_published_posts() -> QuerySet[Post]:
    """Return five newest published posts."""
    return published_posts()[:NEWEST_POSTS_COUNT]


def post_by_slug(slug: str) -> Post | None:
    """Return post by slug or None."""
    return Post.objects.filter(slug=slug).first()


def active_users_count() -> int:
    """Count active users excluding staff."""
    return User.objects.filter(
        is_active=True,
        is_staff=False,
    ).count()


def has_drafts() -> bool:
    """Check if draft posts exist."""
    return Post.objects.filter(
        status=Post.Status.DRAFT
    ).exists()


def published_posts_page(page: int) -> QuerySet[Post]:
    """Return one page of published posts."""
    if page < 1:
        raise ValueError("Page must be positive")

    start = (page - 1) * PAGE_SIZE
    end = start + PAGE_SIZE

    return published_posts()[start:end]

# lvl 2


def posts_with_word_in_title(word: str) -> QuerySet[Post]:
    """Find posts containing word in title."""
    return Post.objects.filter(
        title__icontains=word
    )


def users_with_email_domain(domain: str) -> QuerySet[User]:
    """Find users with matching email domain."""
    return User.objects.filter(
        email__iendswith=f"@{domain}"
    )


def posts_without_category() -> QuerySet[Post]:
    """Return posts without category."""
    return Post.objects.filter(
        category__isnull=True
    )


def categories_by_slugs(
    slugs: list[str],
) -> QuerySet[Category]:
    """Return categories matching given slugs."""
    return Category.objects.filter(
        slug__in=slugs
    )


def posts_in_month(
    year: int,
    month: int,
) -> QuerySet[Post]:
    """Return posts created in a specific month."""
    return Post.objects.filter(
        created_at__year=year,
        created_at__month=month,
    )


def posts_last_days(days: int) -> QuerySet[Post]:
    """Return posts created in the last days."""
    start_date = timezone.now() - timedelta(days=days)

    return Post.objects.filter(
        created_at__gte=start_date
    )


def posts_between(
    start: date,
    end: date,
) -> QuerySet[Post]:
    """Return posts within inclusive date range."""
    return Post.objects.filter(
        created_at__date__range=(start, end)
    )

# lvl 3

def author_published_posts(
    email: str,
) -> QuerySet[Post]:
    """Return published posts by author email."""
    return Post.objects.filter(
        status=Post.Status.PUBLISHED,
        author__email__iexact=email,
    )


def posts_with_tag(
    tag_slug: str,
) -> QuerySet[Post]:
    """Return posts with the specified tag."""
    return Post.objects.filter(
        tags__slug=tag_slug
    )


def comments_in_category(
    category_slug: str,
) -> QuerySet[Comment]:
    """Return comments on posts in category."""
    return Comment.objects.filter(
        post__category__slug=category_slug
    )


def users_with_published_posts() -> QuerySet[User]:
    """Return unique users with published posts."""
    return User.objects.filter(
        posts__status=Post.Status.PUBLISHED
    ).distinct()


def posts_without_tags() -> QuerySet[Post]:
    """Return posts without any tags."""
    return Post.objects.filter(
        tags__isnull=True
    )


def users_without_comments() -> QuerySet[User]:
    """Return users who never wrote comments."""
    return User.objects.filter(
        comments__isnull=True
    )


def posts_with_both_tags(
    first_slug: str,
    second_slug: str,
) -> QuerySet[Post]:
    """Return posts containing both tags."""
    return (
        Post.objects.filter(
            tags__slug=first_slug
        )
        .filter(
            tags__slug=second_slug
        )
        .distinct()
    )

# lvl 4

def search_posts(text: str) -> QuerySet[Post]:
    """Search posts by title or body."""
    return Post.objects.filter(
        Q(title__icontains=text)
        | Q(body__icontains=text)
    )


def published_posts_missing_info() -> QuerySet[Post]:
    """Find published posts missing category or tags."""
    return (
        Post.objects.filter(
            status=Post.Status.PUBLISHED
        )
        .filter(
            Q(category__isnull=True)
            | Q(tags__isnull=True)
        )
        .distinct()
    )


def edited_posts() -> QuerySet[Post]:
    """Return posts edited over one hour later."""
    return Post.objects.filter(
        updated_at__gt=F("created_at") + EDIT_THRESHOLD
    )


def comments_by_post_author() -> QuerySet[Comment]:
    """Find comments written by the post author."""
    return Comment.objects.filter(
        author_id=F("post__author_id")
    )


def comments_before_post() -> QuerySet[Comment]:
    """Find comments older than their post."""
    return Comment.objects.filter(
        created_at__lt=F("post__created_at")
    )

# lvl 6

def published_authors_emails() -> list[str]:
    """Return unique sorted published author emails."""
    return list(
        User.objects.filter(
            posts__status=Post.Status.PUBLISHED
        )
        .order_by("email")
        .values_list("email", flat=True)
        .distinct()
    )


def published_posts_overview() -> list[dict[str, Any]]:
    """Return short overview of published posts."""
    return list(
        Post.objects.filter(
            status=Post.Status.PUBLISHED
        )
        .order_by("pk")
        .values(
            "title",
            author_email=F("author__email"),
            category_name=Coalesce(
                "category__name",
                Value(UNCATEGORIZED),
                output_field=CharField(),
            ),
        )
    )

# lvl 6

def posts_stats() -> dict[str, Any]:
    """Calculate global statistics for all posts."""
    return Post.objects.aggregate(
        total=Count("pk"),
        published=Count(
            "pk",
            filter=Q(
                status=Post.Status.PUBLISHED
            ),
        ),
        drafts=Count(
            "pk",
            filter=Q(
                status=Post.Status.DRAFT
            ),
        ),
        first_post_at=Min("created_at"),
        last_post_at=Max("created_at"),
    )


def average_comments_per_post() -> float:
    """Calculate average comments on published posts."""
    result = (
        Post.objects.filter(
            status=Post.Status.PUBLISHED
        )
        .annotate(
            comment_count=Count("comments")
        )
        .aggregate(
            average=Avg("comment_count")
        )
    )

    average = result["average"]

    return round(
        average or 0.0,
        ROUND_DIGITS,
    )

# lvl 7

def categories_with_post_count() -> QuerySet[Category]:
    """Return categories annotated with post totals."""
    return Category.objects.annotate(
        post_count=Count("posts")
    ).order_by(
        "-post_count",
        "name",
    )


def categories_with_published_count() -> QuerySet[Category]:
    """Count published posts in each category."""
    return Category.objects.annotate(
        published_count=Count(
            "posts",
            filter=Q(
                posts__status=Post.Status.PUBLISHED
            ),
        )
    ).order_by("name")


def top_authors() -> QuerySet[User]:
    """Return five authors with most published posts."""
    return (
        User.objects.annotate(
            published_count=Count(
                "posts",
                filter=Q(
                    posts__status=Post.Status.PUBLISHED
                ),
            )
        )
        .order_by(
            "-published_count",
            "email",
        )[:NEWEST_POSTS_COUNT]
    )


def popular_tags(min_posts: int) -> QuerySet[Tag]:
    """Return tags used in enough posts."""
    return (
        Tag.objects.annotate(
            post_count=Count("posts")
        )
        .filter(
            post_count__gte=min_posts
        )
        .order_by(
            "-post_count",
            "name",
        )
    )


def posts_per_status() -> list[dict[str, Any]]:
    """Count posts grouped by status."""
    return list(
        Post.objects.values("status")
        .annotate(
            count=Count("pk")
        )
        .order_by("status")
    )


def users_activity() -> QuerySet[User]:
    """Return post and comment counts for users."""
    return User.objects.annotate(
        post_count=Count(
            "posts",
            distinct=True,
        ),
        comment_count=Count(
            "comments",
            distinct=True,
        ),
    )

# lvl 8

def search_users_by_full_name(
    text: str,
) -> QuerySet[User]:
    """Search combined first and last name."""
    return User.objects.annotate(
        full_name=Concat(
            "first_name",
            Value(" "),
            "last_name",
        )
    ).filter(
        full_name__icontains=text
    )


def published_posts_per_month() -> list[dict[str, Any]]:
    """Count published posts by month."""
    return list(
        Post.objects.filter(
            status=Post.Status.PUBLISHED
        )
        .annotate(
            month=TruncMonth("created_at")
        )
        .values("month")
        .annotate(
            count=Count("pk")
        )
        .order_by("month")
    )


def posts_with_popularity() -> QuerySet[Post]:
    """Classify posts using comment counts."""
    return Post.objects.annotate(
        comment_count=Count("comments")
    ).annotate(
        popularity=Case(
            When(
                comment_count__gte=HOT_COMMENTS,
                then=Value("hot"),
            ),
            When(
                comment_count__gte=NORMAL_COMMENTS,
                then=Value("normal"),
            ),
            default=Value("quiet"),
            output_field=CharField(),
        )
    )

# lvl 9

def get_or_create_tag(
    name: str,
) -> tuple[Tag, bool]:
    """Find or create a unique tag by slug."""
    return Tag.objects.get_or_create(
        slug=slugify(name),
        defaults={"name": name},
    )


def publish_old_drafts(days: int) -> int:
    """Publish drafts older than specified days."""
    now = timezone.now()

    return Post.objects.filter(
        status=Post.Status.DRAFT,
        created_at__lt=now - timedelta(days=days),
    ).update(
        status=Post.Status.PUBLISHED,
        updated_at=now,
    )


def tag_category_posts(
    category_slug: str,
    tag_slug: str,
) -> int:
    """Attach a tag to all posts of a category."""
    posts = Post.objects.filter(
        category__slug=category_slug
    )

    count = posts.count()

    tag = Tag.objects.get(
        slug=tag_slug
    )

    tag.posts.add(*posts)

    return count


def merge_categories(
    source_slug: str,
    target_slug: str,
) -> int:
    """Move posts to another category and delete source."""
    from django.db import transaction

    if source_slug == target_slug:
        return 0

    with transaction.atomic():
        target = Category.objects.get(
            slug=target_slug
        )

        moved = Post.objects.filter(
            category__slug=source_slug
        ).update(
            category=target
        )

        Category.objects.filter(
            slug=source_slug
        ).delete()

    return moved


def delete_inactive_users_comments() -> int:
    """Delete comments made by inactive users."""
    deleted, _details = Comment.objects.filter(
        author__is_active=False
    ).delete()

    return deleted

# lvl 10

def published_feed() -> list[str]:
    """Build published feed with one SQL query."""
    posts = (
        Post.objects.filter(
            status=Post.Status.PUBLISHED
        )
        .select_related(
            "author",
            "category",
        )
        .order_by(
            "-created_at",
            "-pk",
        )[:FEED_SIZE]
    )

    return [
        (
            f"{post.title} | "
            f"{post.author.email} | "
            f"{post.category.name if post.category else UNCATEGORIZED}"
        )
        for post in posts
    ]


def newest_posts_with_tags() -> list[str]:
    """Build recent post lines with tags efficiently."""
    posts = (
        Post.objects.order_by(
            "-created_at",
            "-pk",
        )
        .prefetch_related("tags")[:RECENT_POSTS_SIZE]
    )

    return [
        (
            f"{post.title}: "
            f"{', '.join(tag.name for tag in post.tags.all())}"
        )
        for post in posts
    ]


def categories_with_published_posts() -> dict[str, list[str]]:
    """Return categories and published post titles."""
    categories = Category.objects.prefetch_related(
        Prefetch(
            "posts",
            queryset=Post.objects.filter(
                status=Post.Status.PUBLISHED
            ).order_by(
                "-created_at",
                "-pk",
            ),
            to_attr="published_posts",
        )
    )

    return {
        category.name: [
            post.title
            for post in category.published_posts
        ]
        for category in categories
    }

# lvl 11

def posts_with_last_comment() -> QuerySet[Post]:
    """Annotate posts with newest comment text."""
    newest_comment = (
        Comment.objects.filter(
            post_id=OuterRef("pk")
        )
        .order_by(
            "-created_at",
            "-pk",
        )
        .values("body")[:1]
    )

    return Post.objects.filter(
        status=Post.Status.PUBLISHED
    ).annotate(
        last_comment=Subquery(newest_comment)
    )


def posts_with_staff_comments() -> QuerySet[Post]:
    """Find posts commented on by staff members."""
    staff_comments = Comment.objects.filter(
        post_id=OuterRef("pk"),
        author__is_staff=True,
    )

    return Post.objects.filter(
        Exists(staff_comments)
    )


def users_with_draft_as_latest_post() -> QuerySet[User]:
    """Find users whose newest post is a draft."""
    latest_post = (
        Post.objects.filter(
            author_id=OuterRef("pk")
        )
        .order_by(
            "-created_at",
            "-pk",
        )
        .values("status")[:1]
    )

    return User.objects.annotate(
        latest_post_status=Subquery(latest_post)
    ).filter(
        latest_post_status=Post.Status.DRAFT
    )

QUERIES = {
    1: categories_by_name,
    2: published_posts,
    3: newest_published_posts,
    4: post_by_slug,
    5: active_users_count,
    6: has_drafts,
    7: published_posts_page,
    8: posts_with_word_in_title,
    9: users_with_email_domain,
    10: posts_without_category,
    11: categories_by_slugs,
    12: posts_in_month,
    13: posts_last_days,
    14: posts_between,
    15: author_published_posts,
    16: posts_with_tag,
    17: comments_in_category,
    18: users_with_published_posts,
    19: posts_without_tags,
    20: users_without_comments,
    21: posts_with_both_tags,
    22: search_posts,
    23: published_posts_missing_info,
    24: edited_posts,
    25: comments_by_post_author,
    26: comments_before_post,
    27: published_authors_emails,
    28: published_posts_overview,
    29: posts_stats,
    30: average_comments_per_post,
    31: categories_with_post_count,
    32: categories_with_published_count,
    33: top_authors,
    34: popular_tags,
    35: posts_per_status,
    36: users_activity,
    37: search_users_by_full_name,
    38: published_posts_per_month,
    39: posts_with_popularity,
    40: get_or_create_tag,
    41: publish_old_drafts,
    42: tag_category_posts,
    43: merge_categories,
    44: delete_inactive_users_comments,
    45: published_feed,
    46: newest_posts_with_tags,
    47: categories_with_published_posts,
    48: posts_with_last_comment,
    49: posts_with_staff_comments,
    50: users_with_draft_as_latest_post,
}
