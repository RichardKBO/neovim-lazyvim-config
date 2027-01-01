from rest_framework.test import APITestCase


class HealthApiTest(APITestCase):
    def test_health_returns_json_status(self):
        response = self.client.get("/api/health/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "ok"})
