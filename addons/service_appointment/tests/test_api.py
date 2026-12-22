import json

from odoo.tests import HttpCase, new_test_user, tagged
from odoo.tools import mute_logger


@tagged("post_install", "-at_install")
class TestServiceAppointmentApi(HttpCase):
    def setUp(self):
        super().setUp()
        self.service = self.env["service.type"].create(
            {"name": "API Service", "duration": 1, "price": 100}
        )
        self.partner = self.env["res.partner"].create({"name": "API Customer"})
        self.url = "/api/service_appointment/appointments"

    def _post(self, **params):
        body = {"jsonrpc": "2.0", "method": "call", "params": params}
        response = self.url_open(
            self.url,
            data=json.dumps(body),
            headers={"Content-Type": "application/json"},
        )
        return response.json()

    def test_public_service_list(self):
        response = self.url_open("/api/service_appointment/services")
        self.assertEqual(response.status_code, 200)
        self.assertIn("API Service", [service["name"] for service in response.json()])

    def test_create_appointment(self):
        new_test_user(
            self.env, login="api_user", groups="service_appointment.group_user"
        )
        self.authenticate("api_user", "api_user")
        result = self._post(
            service_id=self.service.id,
            partner_id=self.partner.id,
            start="2030-01-01 10:00:00",
        )["result"]
        self.assertEqual(result["state"], "draft")
        self.assertEqual(result["end"], "2030-01-01 11:00:00")

    @mute_logger("odoo.http")
    def test_login_is_required(self):
        response = self._post(
            service_id=self.service.id,
            partner_id=self.partner.id,
            start="2030-01-01 10:00:00",
        )
        self.assertIn("error", response)
