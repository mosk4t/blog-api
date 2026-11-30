"""Blog API serializers: ids in the requests, objects in the answers."""

from rest_framework import serializers

from apps.auths.models import User
from apps.blog.models import Category, Comment, Post, Tag

class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ["id", "name", "slug"]

class TagSerializer(serializers.ModelSerializer):
    class Meta:
        model = Tag
        fields = ["id", "name", "slug"]

class AuthorSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ["id", "first_name", "last_name"]

class PostListSerializer(serializers.ModelSerializer):
    """A post in the list: author, category and tags are objects."""

    author = AuthorSerializer(read_only=True)
    category = CategorySerializer(read_only=True)
    tags = TagSerializer(many=True, read_only=True)
    comments_count = serializers.IntegerField(read_only=True)

    class Meta:
        model = Post
        fields = [
            "id", "title", "slug", "author", "category",
            "tags", "comments_count", "created_at",
        ]

class PostDetailSerializer(PostListSerializer):
    """One post: the fields of the list + body and updated_at."""

    class Meta(PostListSerializer.Meta):
        fields = [*PostListSerializer.Meta.fields, "body", "updated_at"]

class PostWriteSerializer(serializers.ModelSerializer):
    """Input for create and change: category and tags are ids."""

    class Meta:
        model = Post
        fields = ["title", "body", "category", "tags", "status"]

class CommentSerializer(serializers.ModelSerializer):
    """The client sends only body. The author comes back as an object."""

    author = AuthorSerializer(read_only=True)

    class Meta:
        model = Comment
        fields = ["id", "author", "body", "created_at"]