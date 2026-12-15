from types import SimpleNamespace
from unittest.mock import patch

from cloudinary.exceptions import Error as CloudinaryError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.contrib.auth.models import User
from django.urls import reverse
from requests.exceptions import RequestException

from .models import MediaModel, NewsModel


class MediaUploadTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="uploader", password="password")
        self.post = NewsModel.objects.create(
            author=self.user,
            title="Test post",
            post="Post body",
        )
        self.client.force_login(self.user)
        self.cloudinary_config_patch = patch(
            "rebbletapp.views.cloudinary.config",
            return_value=SimpleNamespace(
                cloud_name="test-cloud",
                api_key="test-key",
                api_secret="test-secret",
            ),
        )
        self.cloudinary_config_mock = self.cloudinary_config_patch.start()
        self.addCleanup(self.cloudinary_config_patch.stop)

    def upload(self):
        return self.client.post(
            reverse("media", args=[self.post.pk]),
            {"media": SimpleUploadedFile("photo.jpg", b"image content", "image/jpeg")},
            HTTP_X_REQUESTED_WITH="XMLHttpRequest",
        )

    @patch("rebbletapp.views.cloudinary.uploader.upload")
    def test_upload_sends_file_to_cloudinary_once(self, upload_mock):
        upload_mock.return_value = {
            "secure_url": "https://res.cloudinary.com/example/image/upload/photo.jpg",
            "resource_type": "image",
        }

        response = self.upload()

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()["success"])
        upload_mock.assert_called_once()
        media = MediaModel.objects.get(post=self.post, user=self.user)
        self.assertIsNone(media.media)
        self.assertEqual(media.media_type, "image")

    @patch("rebbletapp.views.cloudinary.uploader.upload")
    def test_cloudinary_failure_returns_json_error(self, upload_mock):
        upload_mock.side_effect = CloudinaryError("Cloudinary unavailable")

        response = self.upload()

        self.assertEqual(response.status_code, 502)
        self.assertFalse(response.json()["success"])
        self.assertIn("Cloudinary rejected", response.json()["error"])
        self.assertFalse(MediaModel.objects.exists())

    @patch("rebbletapp.views.cloudinary.uploader.upload")
    def test_cloudinary_network_failure_returns_json_error(self, upload_mock):
        upload_mock.side_effect = RequestException("Network unavailable")

        response = self.upload()

        self.assertEqual(response.status_code, 502)
        self.assertFalse(response.json()["success"])
        self.assertFalse(MediaModel.objects.exists())

    @patch("rebbletapp.views.cloudinary.uploader.upload")
    def test_missing_cloudinary_credentials_are_reported(self, upload_mock):
        self.cloudinary_config_mock.return_value = SimpleNamespace(
            cloud_name=None,
            api_key=None,
            api_secret=None,
        )

        response = self.upload()

        self.assertEqual(response.status_code, 503)
        self.assertIn("CLOUDINARY_CLOUD_NAME", response.json()["error"])
        upload_mock.assert_not_called()

