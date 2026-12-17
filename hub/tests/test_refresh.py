import os
from unittest.mock import patch

from django.test import TestCase, Client


class RefreshEndpointTests(TestCase):
    def test_machine_refresh_requires_explicit_secret(self):
        client = Client(enforce_csrf_checks=True)
        with patch.dict(os.environ, {"DEVPULSE_REFRESH_TOKEN": "test-refresh-only"}):
            self.assertEqual(client.get('/internal/refresh/').status_code, 405)
            self.assertEqual(client.post('/internal/refresh/').status_code, 403)
            with patch('hub.views.call_command') as command:
                response = client.post('/internal/refresh/', HTTP_AUTHORIZATION='Bearer test-refresh-only')
                self.assertEqual(response.status_code, 200)
                command.assert_called_once()
        with patch.dict(os.environ, {"DEVPULSE_REFRESH_TOKEN": ""}):
            self.assertEqual(client.post('/internal/refresh/', HTTP_AUTHORIZATION='Bearer ').status_code, 403)
