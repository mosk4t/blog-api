"""Reusable model and API constants."""

MAX_CATEGORY_NAME = 100
MAX_TAG_NAME = 50
MAX_POST_TITLE = 200

POST_PAGE_SIZE = 10 
DEFAULT_POST_SLUG = "post"
FIRST_SLUG_SUFFIX = 2
POST_NOT_FOUND_MESSAGE = "Post not found."

CACHE_TIMEOUT = 10 * 60 # 10 minutes in seconds 
CATEGORIES_CACHE_KEY = "categories"
TAGS_CACHE_KEY = "tags"

NEW_COMMENT_SUBJECT = 'New comment on "{title}"'
NEW_COMMENT_MESSAGE = "{author} wrote a comment on your post:\n\n{body}"