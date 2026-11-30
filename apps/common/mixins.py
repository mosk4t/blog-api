"""Mixins are shared by the API views of all apps."""

from typing import Any

from rest_framework.serializers import BaseSerializer


class ValidationMixin:
    """Checks the request data with a serializer. Wrong data answers 400."""

    def get_valid_serializer(
            self, 
            serializer_class: type[BaseSerializer], 
            data: Any, 
            instance: Any = None, 
            partial: bool = False,
            ) -> BaseSerializer: 
                serializer = serializer_class(instance, data=data, partial=partial)
                serializer.is_valid(raise_exception=True)
                return serializer