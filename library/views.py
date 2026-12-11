from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import viewsets, status
from rest_framework.filters import SearchFilter
from rest_framework.permissions import IsAuthenticatedOrReadOnly
from rest_framework.response import Response

from library.filters import BookFilter
from library.models import Book, Author, Genre
from library.permissions import IsOwnerOrReadOnly
from library.serializers import BookSerializer, BookCreateUpdateSerializer, AuthorSerializer, GenreSerializer

from django.db.models import ProtectedError

class BookViewSet(viewsets.ModelViewSet):
    permission_classes = (IsAuthenticatedOrReadOnly, IsOwnerOrReadOnly, )
    queryset = Book.objects.select_related('author').prefetch_related('genres')
    filter_backends = (DjangoFilterBackend, SearchFilter)
    filterset_class = BookFilter
    search_fields = ('title', 'author__last_name')

    def get_serializer_class(self):
        if self.action in ['create', 'update', 'partial_update']:
            return BookCreateUpdateSerializer
        else:
            return BookSerializer

    def perform_create(self, serializer):
        serializer.save(added_by=self.request.user)

class AuthorViewSet(viewsets.ModelViewSet):
    permission_classes = (IsAuthenticatedOrReadOnly, IsOwnerOrReadOnly, )
    queryset = Author.objects.prefetch_related('books')
    serializer_class = AuthorSerializer

    def perform_create(self, serializer):
        serializer.save(added_by=self.request.user)

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        try:
            self.perform_destroy(instance)
            return Response(status=status.HTTP_204_NO_CONTENT)
        except ProtectedError:
            return Response(status=status.HTTP_409_CONFLICT, data={'detail': 'Cannot delete author with associated books'})


class GenreViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Genre.objects.prefetch_related('books')
    serializer_class = GenreSerializer