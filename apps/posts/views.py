from rest_framework import permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from .models import Post
from .permissions import (
    IsAuthorCanEdit,
    IsAuthorOrAdminCanDelete,
    IsModeratorOrAdminCanPublish,
)
from .serializers import PostSerializer


class PostViewSet(viewsets.ModelViewSet):
    serializer_class = PostSerializer
    http_method_names = ['get', 'post', 'patch', 'delete', 'head', 'options']

    def get_queryset(self):
        if self.action == 'list':
            return Post.objects.filter(is_published=True)
        return Post.objects.all()

    def get_permissions(self):
        if self.action == 'list':
            permission_classes = [permissions.AllowAny]
        elif self.action == 'create':
            permission_classes = [permissions.IsAuthenticated]
        elif self.action == 'partial_update':
            permission_classes = [permissions.IsAuthenticated, IsAuthorCanEdit]
        elif self.action == 'destroy':
            permission_classes = [permissions.IsAuthenticated, IsAuthorOrAdminCanDelete]
        elif self.action == 'publish':
            permission_classes = [IsModeratorOrAdminCanPublish]
        else:
            permission_classes = [permissions.IsAuthenticated]
        return [permission() for permission in permission_classes]

    def perform_create(self, serializer):
        serializer.save(author=self.request.user, is_published=False)

    @action(detail=True, methods=['post'])
    def publish(self, request, pk=None):
        post = self.get_object()
        post.is_published = True
        post.save(update_fields=['is_published'])
        serializer = self.get_serializer(post)
        return Response(serializer.data, status=status.HTTP_200_OK)
