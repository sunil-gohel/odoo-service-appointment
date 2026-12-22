from datetime import datetime

from odoo.exceptions import AccessError, UserError
from odoo.tests import Form, TransactionCase, new_test_user, tagged


@tagged("post_install", "-at_install")
class TestCrmLead(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.user = new_test_user(
            cls.env, login="lead_user", groups="service_appointment.group_user"
        )
        cls.other_user = new_test_user(
            cls.env, login="lead_other", groups="service_appointment.group_user"
        )
        # Can use CRM, but has no appointment access.
        cls.sales_user = new_test_user(
            cls.env, login="lead_sales", groups="sales_team.group_sale_salesman"
        )
        cls.partner = cls.env["res.partner"].create({"name": "Lead Customer"})
        cls.service = cls.env["service.type"].create(
            {"name": "Lead Service", "duration": 1, "price": 100}
        )
        # No salesperson, so every sales user can open this lead.
        cls.lead = cls.env["crm.lead"].create(
            {"name": "Test Lead", "partner_id": cls.partner.id, "user_id": False}
        )

    def _book(self, lead, user, hour=10):
        """Book from the lead button and save the form, like a user does."""
        action = lead.with_user(user).action_book_appointment()
        model = self.env[action["res_model"]].with_user(user)
        form = Form(model.with_context(**action["context"]))
        form.service_id = self.service
        form.start_datetime = datetime(2030, 1, 1, hour)
        return form.save()

    def test_book_fills_customer_and_lead(self):
        appointment = self._book(self.lead, self.user)
        self.assertEqual(appointment.partner_id, self.partner)
        self.assertEqual(appointment.lead_id, self.lead)
        self.assertEqual(appointment.user_id, self.user)

    def test_book_needs_customer(self):
        lead = self.env["crm.lead"].create({"name": "No Customer", "user_id": False})
        with self.assertRaisesRegex(UserError, "Set a customer"):
            lead.with_user(self.user).action_book_appointment()

    def test_smart_button_shows_only_this_lead(self):
        other_lead = self.lead.copy({"partner_id": self.partner.id, "user_id": False})
        appointments = self._book(self.lead, self.user, 8) | self._book(
            self.lead, self.user, 12
        )
        self._book(other_lead, self.user, 15)
        lead = self.lead.with_user(self.user)
        self.assertEqual(lead.service_appointment_count, 2)
        action = lead.action_view_service_appointments()
        found = self.env["service.appointment"].search(action["domain"])
        self.assertEqual(found, appointments)

    def test_count_respects_record_rules(self):
        self._book(self.lead, self.user)
        self.assertEqual(
            self.lead.with_user(self.other_user).service_appointment_count, 0
        )

    def test_lead_opens_without_appointment_access(self):
        self._book(self.lead, self.user)
        lead = self.lead.with_user(self.sales_user)
        with Form(lead) as form:
            form.name = "Renamed Lead"
        self.assertEqual(self.lead.name, "Renamed Lead")
        arch = lead.get_view(view_type="form")["arch"]
        self.assertNotIn("action_book_appointment", arch)
        self.assertNotIn("service_appointment_count", arch)
        with self.assertRaises(AccessError):
            lead.read(["service_appointment_count"])

    def test_appointment_opens_when_lead_is_hidden(self):
        """The lead can belong to another salesperson than the appointment."""
        appointment = self._book(self.lead, self.user)
        self.lead.user_id = self.other_user
        self.env.invalidate_all()
        with self.assertRaises(AccessError):
            self.lead.with_user(self.user).read(["name"])
        with Form(appointment.with_user(self.user)) as form:
            form.note = "Call first"
        self.assertEqual(appointment.note, "Call first")
