from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from .models import Post


User = get_user_model()


class PostAPITests(APITestCase):
    def setUp(self):
        self.author = User.objects.create_user(username='author', password='pass12345')
        self.other_user = User.objects.create_user(username='other', password='pass12345')
        self.admin = User.objects.create_user(
            username='admin',
            password='pass12345',
            is_staff=True,
        )
        self.moderator = User.objects.create_user(username='moderator', password='pass12345')
        moderators = Group.objects.create(name='moderators')
        self.moderator.groups.add(moderators)

        self.published_post = Post.objects.create(
            title='Published',
            text='Visible text',
            author=self.author,
            is_published=True,
        )
        self.draft_post = Post.objects.create(
            title='Draft',
            text='Hidden text',
            author=self.author,
            is_published=False,
        )

    def test_guest_sees_only_published_posts(self):
        response = self.client.get(reverse('posts-list'))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        titles = {post['title'] for post in response.data}
        self.assertEqual(titles, {'Published'})

    def test_created_post_is_unpublished(self):
        self.client.force_authenticate(self.author)

        response = self.client.post(
            reverse('posts-list'),
            {'title': 'New post', 'text': 'New text', 'is_published': True},
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        post = Post.objects.get(title='New post')
        self.assertEqual(post.author, self.author)
        self.assertFalse(post.is_published)

    def test_author_can_patch_own_post(self):
        self.client.force_authenticate(self.author)

        response = self.client.patch(
            reverse('posts-detail', kwargs={'pk': self.draft_post.pk}),
            {'title': 'Updated'},
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.draft_post.refresh_from_db()
        self.assertEqual(self.draft_post.title, 'Updated')

    def test_other_user_cannot_patch_post(self):
        self.client.force_authenticate(self.other_user)

        response = self.client.patch(
            reverse('posts-detail', kwargs={'pk': self.draft_post.pk}),
            {'title': 'Forbidden'},
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_moderator_can_publish_post(self):
        self.client.force_authenticate(self.moderator)

        response = self.client.post(
            reverse('posts-publish', kwargs={'pk': self.draft_post.pk}),
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.draft_post.refresh_from_db()
        self.assertTrue(self.draft_post.is_published)

    def test_regular_user_cannot_publish_post(self):
        self.client.force_authenticate(self.other_user)

        response = self.client.post(
            reverse('posts-publish', kwargs={'pk': self.draft_post.pk}),
        )

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_admin_can_delete_any_post(self):
        self.client.force_authenticate(self.admin)

        response = self.client.delete(
            reverse('posts-detail', kwargs={'pk': self.draft_post.pk}),
        )

        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Post.objects.filter(pk=self.draft_post.pk).exists())
