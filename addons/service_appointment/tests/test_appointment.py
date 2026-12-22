from datetime import datetime

from psycopg2 import IntegrityError

from odoo.exceptions import AccessError, UserError, ValidationError
from odoo.tests import TransactionCase, new_test_user, tagged
from odoo.tools import mute_logger


@tagged("post_install", "-at_install")
class TestServiceAppointment(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.user = new_test_user(
            cls.env, login="apt_user", groups="service_appointment.group_user"
        )
        cls.other_user = new_test_user(
            cls.env, login="apt_other", groups="service_appointment.group_user"
        )
        cls.partner = cls.env["res.partner"].create({"name": "Test Customer"})
        cls.product = cls.env["product.product"].create(
            {"name": "Test Service Product", "detailed_type": "service"}
        )
        cls.service = cls.env["service.type"].create(
            {
                "name": "Test Service",
                "duration": 1.5,
                "price": 700,
                "product_id": cls.product.id,
            }
        )

    def _create(self, hour=10, user=None, **extra):
        user = user or self.user
        return (
            self.env["service.appointment"]
            .with_user(user)
            .create(
                {
                    "partner_id": self.partner.id,
                    "service_id": self.service.id,
                    "start_datetime": datetime(2030, 1, 1, hour),
                    **extra,
                }
            )
        )

    def test_defaults_from_service(self):
        appointment = self._create()
        self.assertTrue(appointment.name.startswith("APT/"))
        self.assertEqual(appointment.user_id, self.user)
        self.assertEqual(appointment.price, 700)
        self.assertEqual(appointment.end_datetime, datetime(2030, 1, 1, 11, 30))

    def test_overlap_is_blocked(self):
        self._create(hour=10).action_confirm()
        overlapping = self._create(hour=11)
        with self.assertRaises(ValidationError):
            overlapping.action_confirm()

    def test_back_to_back_and_other_user_allowed(self):
        self._create(hour=10, duration=1).action_confirm()
        self._create(hour=11).action_confirm()
        self._create(hour=10, user=self.other_user).action_confirm()

    def test_invalid_state_change(self):
        with self.assertRaises(UserError):
            self._create().action_done()

    def test_confirmed_cannot_be_deleted(self):
        appointment = self._create()
        appointment.action_confirm()
        with self.assertRaises(UserError):
            appointment.sudo().unlink()

    def test_quotation_created_once(self):
        appointment = self._create()
        with self.assertRaises(UserError):
            appointment.action_create_quotation()
        appointment.action_confirm()
        appointment.action_create_quotation()
        order = appointment.sale_order_id
        self.assertEqual(order.partner_id, self.partner)
        self.assertEqual(order.order_line.product_id, self.product)
        self.assertEqual(order.order_line.price_unit, 700)
        appointment.action_create_quotation()
        self.assertEqual(appointment.sale_order_id, order)

    def test_user_cannot_read_others_appointment(self):
        appointment = self._create()
        with self.assertRaises(AccessError):
            appointment.with_user(self.other_user).read(["name"])

    def test_partner_count(self):
        self._create(hour=8)
        self._create(hour=12)
        self.assertEqual(self.partner.service_appointment_count, 2)

    @mute_logger("odoo.sql_db")
    def test_duration_must_be_positive(self):
        with self.assertRaises(IntegrityError):
            self._create(duration=0)
