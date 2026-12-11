from django.test import TestCase
from rest_framework.test import APIClient
from rest_framework import status
from .models import Author, Book, Genre
from datetime import datetime
from django.contrib.auth.models import User

class BookAPITestCase(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create_user(username='admin', password='1234')
        self.user2 = User.objects.create_user(username='user2', password='1234')
        self.author = Author.objects.create(first_name='Varlam', last_name='Shalamov',
                                                   country='Soviet Union', birth_date=datetime(1933, 12, 17))
        self.author2 = Author.objects.create(first_name='Boris', last_name='Kagar',
                                             country='Russia', birth_date=datetime(1945, 12, 23))
        self.author3 = Author.objects.create(first_name='Bob', last_name='Marley',
                                             country='South Korea', birth_date=datetime(1948, 12, 24),
                                             added_by=self.user)
        self.genre = Genre.objects.create(name='Test genre', brief_description='Test genre description')
        self.book = Book.objects.create(
            title='Shock therapy',
            author=self.author,
            year_published=1969,
            description='Stories about labour camps'
        )
        self.book2 = Book.objects.create(
            title='Shock therapy2',
            author=self.author,
            year_published=1970,
            description='Stories about labour camps and terror'
        )
        self.book3 = Book.objects.create(
            title='Periphery empire',
            author=self.author2,
            year_published=1960,
            description='History and geopolitics'
        )
        self.book4 = Book.objects.create(
            title='Old boy',
            author=self.author3,
            year_published=1960,
            description='Harsh story about revenge'
        )

    def test_get_book_list(self):
        response = self.client.get('/api/books/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        books = response.data['results']
        self.assertGreaterEqual(len(books), 3)

    def test_get_author_books(self):
        response = self.client.get(f'/api/books/?author={self.author2.id}')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        books = response.data['results']
        self.assertGreaterEqual(len(books), 1)
        for book in books:
            self.assertEqual(book['author_detail']['id'], self.author2.id)

    def test_create_book(self):
        self.client.force_authenticate(user=self.user)
        url = '/api/books/'
        data = {
            'title': 'Kolyma tells',
            'author': self.author.id,
            'year_published': 1955,
            'description': 'Stories about labour camps',
            'genres': [self.genre.id],
        }
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_unauthorized_create_book(self):
        url = '/api/books/'
        data = {
            'title': 'One day of ',
            'author': self.author.id,
            'year_published': 1915,
            'description': 'Stories about labour camps 2',
            'genres': [self.genre.id],
        }
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_get_token(self):
        url = '/api/token/'
        data = {'username': 'admin',
                'password': '1234'
        }
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('access', response.data)
        self.assertIn('refresh', response.data)


    def test_wrong_password_get_token(self):
        url = '/api/token/'
        data = {'username': 'admin',
                'password': '5678'}
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def _get_titles(self, query):
        response = self.client.get(f'/api/books/{query}')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        return sorted(book['title'] for book in response.data['results'])

    def test_search_books(self):
        titles = self._get_titles('?search=shock')
        self.assertEqual(titles, ['Shock therapy', 'Shock therapy2'])
        book_title = self._get_titles('?search=empire')
        self.assertEqual(book_title, ['Periphery empire'])
        book_author = self._get_titles('?search=shalam')
        self.assertEqual(book_author, ['Shock therapy', 'Shock therapy2'])
        book_two_words = self._get_titles('?search=shal shock')
        self.assertEqual(book_two_words, ['Shock therapy', 'Shock therapy2'])
        book_two_words_error = self._get_titles('?search=shal periphery')
        self.assertEqual(book_two_words_error, [])
        book_using_filter = self._get_titles('?title=shalam')
        self.assertEqual(book_using_filter, [])

    def test_filter_books_by_title_case_insensitive(self):
        titles = self._get_titles('?title=SHOCK')
        self.assertEqual(titles, ['Shock therapy', 'Shock therapy2'])

    def test_filter_books_by_partial_title(self):
        titles = self._get_titles('?title=riph')
        self.assertEqual(titles, ['Periphery empire'])

    def test_filter_books_by_title_no_match(self):
        titles = self._get_titles('?title=nonexistent')
        self.assertEqual(titles, [])

    def test_filter_books_by_title_and_author(self):
        titles = self._get_titles(f'?title=shock&author={self.author2.id}')
        self.assertEqual(titles, [])
        titles = self._get_titles(f'?title=shock&author={self.author.id}')
        self.assertEqual(titles, ['Shock therapy', 'Shock therapy2'])

    def test_filter_books_by_cyrillic_title(self):
        Book.objects.create(title='Колымские рассказы', author=self.author,
                            year_published=1966, description='Рассказы о лагерях')
        Book.objects.create(title='Левая рука тьмы', author=self.author2,
                            year_published=1969, description='Фантастика')
        # Upper-case query must match a lower-case substring in the middle of a title
        self.assertEqual(self._get_titles('?title=РАССКАЗ'), ['Колымские рассказы'])
        self.assertEqual(self._get_titles('?title=колым'), ['Колымские рассказы'])
        self.assertEqual(self._get_titles('?title=Рука'), ['Левая рука тьмы'])

    def test_get_author_list(self):
        url = '/api/authors/'
        response = self.client.get(url)
        result = response.data['results']
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertGreaterEqual(len(result), 2)

    def test_get_author_detail(self):
        url = f'/api/authors/{self.author.id}/'
        response = self.client.get(url)
        books = response.data['books']
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(books), 2)

    def test_get_genre_list(self):
        url = '/api/genres/'
        response = self.client.get(url)
        genres = response.data['results']
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertGreaterEqual(len(genres), 1)

    def test_patch_book_by_owner(self):
        url = '/api/books/'
        self.client.force_authenticate(user=self.user)

        data = {
            'title': 'Something left',
            'author': self.author2.id,
            'year_published': 1955,
            'description': 'Stories about communism',
            'genres': [self.genre.id],
        }
        response = self.client.post(url, data, format='json')
        new_data = {
            'title': 'Something more left',
        }
        new_url = f'/api/books/{response.data["id"]}/'
        response = self.client.patch(new_url, new_data, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_patch_book_by_not_owner(self):
        url = '/api/books/'
        self.client.force_authenticate(user=self.user)

        data = {
            'title': 'Something sad',
            'author': self.author.id,
            'year_published': 1951,
            'description': 'Stories about deaths',
            'genres': [self.genre.id],
        }
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.client.force_authenticate(user=self.user2)
        new_data = {
            'title': 'Something more terrible',
        }
        new_url = f'/api/books/{response.data["id"]}/'
        response = self.client.patch(new_url, new_data, format='json')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_author_delete_by_owner(self):
        url = '/api/authors/'
        self.client.force_authenticate(user=self.user)

        data ={
            'first_name': 'Frank',
            'last_name': 'Herbert',
            'country': 'USA',
            'birth_date': '1990-01-01',
        }
        response = self.client.post(url, data, format='json')
        new_url = f'/api/authors/{response.data["id"]}/'
        response = self.client.delete(new_url, format='json')
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)

        response = self.client.delete(new_url, format='json')
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_author_delete_by_not_owner(self):
        url = '/api/authors/'
        self.client.force_authenticate(user=self.user)
        data ={
            'first_name': 'Frank',
            'last_name': 'Herbert',
            'country': 'USA',
            'birth_date': '1990-01-01',
        }
        response = self.client.post(url, data, format='json')
        author_id = response.data["id"]
        new_url = f'/api/authors/{response.data["id"]}/'
        self.client.force_authenticate(user=self.user2)
        response = self.client.delete(new_url, format='json')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertTrue(Author.objects.filter(id=author_id).exists())

    def test_author_with_books_protect_delete(self):
        url = f'/api/authors/{self.author3.id}/'
        self.client.force_authenticate(user=self.user)
        response = self.client.delete(url, format='json')
        self.assertEqual(response.status_code, status.HTTP_409_CONFLICT)
        self.assertTrue(Author.objects.filter(id=self.author3.id).exists())
        self.assertTrue(Book.objects.filter(id=self.book4.id).exists())

