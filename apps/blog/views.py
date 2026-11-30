"""Blog API on plain ViewSets: categories, tags, posts and comments."""

from django.core.cache import cache
from django.db.models import Model
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny, IsAuthenticatedOrReadOnly
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.serializers import BaseSerializer
from rest_framework.status import (
    HTTP_200_OK,
    HTTP_201_CREATED,
    HTTP_204_NO_CONTENT,
)
from rest_framework.viewsets import ViewSet

from apps.blog.constants import CACHE_TIMEOUT, CATEGORIES_CACHE_KEY, TAGS_CACHE_KEY
from apps.blog.mixins import PostLookupMixin
from apps.blog.models import Category, Post, Tag
from apps.blog.pagination import PostPagination
from apps.blog.permissions import IsAuthorOrStaffDelete
from apps.blog.serializers import (
    CategorySerializer,
    CommentSerializer,
    PostDetailSerializer,
    PostListSerializer,
    PostWriteSerializer,
    TagSerializer,
)
from apps.blog.tasks import send_new_comment_email
from apps.blog.utils import unique_post_slug
from apps.common.mixins import ValidationMixin

class CachedListViewSet(ViewSet):
    """Only list(), A -> Z. The answer is kept in Redis."""

    permission_classes = [AllowAny]
    model: type[Model]
    serializer_class: type[BaseSerializer]
    cache_key: str

    def list(self, request: Request) -> Response:
        data = cache.get(self.cache_key)
        if data is None:
            queryset = self.model.objects.order_by("name")
            data = self.serializer_class(queryset, many=True).data
            cache.set(self.cache_key, data, CACHE_TIMEOUT)
        return Response(data, status=HTTP_200_OK)

class CategoryViewSet(CachedListViewSet):
    model = Category
    serializer_class = CategorySerializer
    cache_key = CATEGORIES_CACHE_KEY

class TagViewSet(CachedListViewSet):
    model = Tag
    serializer_class = TagSerializer
    cache_key = TAGS_CACHE_KEY

class PostViewSet(ValidationMixin, PostLookupMixin, ViewSet):
    """Reading for everyone, changes for the author, comments as an action."""

    lookup_value_regex = r"\d+"
    permission_classes = [IsAuthenticatedOrReadOnly, IsAuthorOrStaffDelete]

    def list(self, request: Request) -> Response:
        queryset = self.published_posts()
        category = request.query_params.get("category")
        if category:
            queryset = queryset.filter(category__slug=category)
        queryset = self.with_details(queryset).order_by("-created_at", "-pk")
        paginator = PostPagination()
        page = paginator.paginate_queryset(queryset, request, view=self)
        serializer = PostListSerializer(page, many=True)
        return paginator.get_paginated_response(serializer.data)

    def create(self, request: Request) -> Response:
        serializer = self.get_valid_serializer(PostWriteSerializer, request.data)
        post = serializer.save(
            author=request.user,
            slug=unique_post_slug(serializer.validated_data["title"]),
        )
        return self._detail_response(request, post.pk, HTTP_201_CREATED)

    def retrieve(self, request: Request, pk: str) -> Response:
        return self._detail_response(request, pk)

    def partial_update(self, request: Request, pk: str) -> Response:
        post = self._get_post_for_change(request, pk)
        serializer = self.get_valid_serializer(
            PostWriteSerializer, request.data, instance=post, partial=True
        )
        serializer.save()
        return self._detail_response(request, pk)

    def destroy(self, request: Request, pk: str) -> Response:
        post = self._get_post_for_change(request, pk)
        post.delete()
        return Response(status=HTTP_204_NO_CONTENT)

    @action(detail=True, methods=["get", "post"], url_path="comments")
    def comments(self, request: Request, pk: str) -> Response:
        post = self.get_post_or_404(self.published_posts(), pk)
        if request.method == "GET":
            comments = post.comments.select_related("author").order_by("created_at", "pk"
            )
            serializer = CommentSerializer(comments, many=True)
            return Response(serializer.data, status=HTTP_200_OK)
        serializer = self.get_valid_serializer(CommentSerializer, request.data)
        comment = serializer.save(author=request.user, post=post)
        if post.author_id != request.user.pk:
            send_new_comment_email.delay(comment.id)
        return Response(serializer.data, status=HTTP_201_CREATED)

    def _detail_response(
        self, request: Request, pk: str | int, status_code: int = HTTP_200_OK
    ) -> Response:
        post = self.get_post_or_404(
            self.with_details(self.visible_posts(request)), pk
        )
        return Response(PostDetailSerializer(post).data, status=status_code)

    def _get_post_for_change(self, request: Request, pk: str) -> Post:
        post = self.get_post_or_404(self.visible_posts(request), pk)
        self.check_object_permissions(request, post)
        return post