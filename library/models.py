from django.core.validators import MinValueValidator, MaxValueValidator
from django.db import models
from django.utils import timezone
from django.contrib.auth.models import User


class Book(models.Model):
    class Meta:
        ordering = ('id',)
    title = models.CharField(max_length=100)
    author = models.ForeignKey('Author', on_delete=models.PROTECT, related_name='books', verbose_name='Author', help_text='Author')
    year_published = models.SmallIntegerField(
        validators=[MaxValueValidator(timezone.now().year)],
        help_text='Year published. For years BC use negative numbers'
    )
    description = models.TextField()
    genres = models.ManyToManyField('Genre', related_name='books', verbose_name='Genre')
    added_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True,
                                 related_name='added_books', verbose_name='added by')

    def __str__(self):
        return self.title

class Author(models.Model):
    class Meta:
        ordering = ('last_name', 'first_name')

    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    country = models.CharField(max_length=100)
    birth_date = models.DateField(
        help_text='Date of birth. BC years are available'
    )
    added_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='added_authors', verbose_name='added by')

    def __str__(self):
        return f'{self.first_name} {self.last_name}'

class Genre(models.Model):
    class Meta:
        ordering = ('id',)

    name = models.CharField(max_length=100)
    brief_description = models.TextField()

    def __str__(self):
        return f'{self.name}'

