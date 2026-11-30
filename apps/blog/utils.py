"""Unique post slugs with the same rule as in seed: my-post, my-post-2."""

from django.utils.text import slugify

from apps.blog.constants import DEFAULT_POST_SLUG, FIRST_SLUG_SUFFIX, MAX_POST_TITLE
from apps.blog.models import Post

def unique_post_slug(title: str) -> str:
    base = slugify(title)[:MAX_POST_TITLE] or DEFAULT_POST_SLUG
    taken = set(
        Post.objects.filter(slug__startswith=base).values_list("slug", flat=True)
    )
    slug = base
    number = FIRST_SLUG_SUFFIX
    while slug in taken:
        slug = f"{base}-{number}"
        number += 1
    return slug