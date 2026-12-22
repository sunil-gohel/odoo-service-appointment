from odoo import _, fields, models
from odoo.exceptions import UserError


class CrmLead(models.Model):
    _inherit = "crm.lead"

    # The group keeps this field away from sales users without appointment access.
    service_appointment_count = fields.Integer(
        compute="_compute_service_appointment_count",
        groups="service_appointment.group_user",
    )

    def _compute_service_appointment_count(self):
        # One grouped query for all leads, instead of one query per lead.
        counts = dict(
            self.env["service.appointment"]._read_group(
                [("lead_id", "in", self.ids)], ["lead_id"], ["__count"]
            )
        )
        for lead in self:
            lead.service_appointment_count = counts.get(lead, 0)

    def action_book_appointment(self):
        """Open a new appointment form with the customer and lead filled in."""
        self.ensure_one()
        if not self.partner_id:
            raise UserError(
                _(
                    "Set a customer before booking an appointment. "
                    "If the Customer field is not shown, convert the lead to an opportunity first."
                )
            )
        return {
            "type": "ir.actions.act_window",
            "name": _("Book Appointment"),
            "res_model": "service.appointment",
            "view_mode": "form",
            "context": {
                "default_partner_id": self.partner_id.id,
                "default_lead_id": self.id,
            },
        }

    def action_view_service_appointments(self):
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "name": _("Appointments"),
            "res_model": "service.appointment",
            "view_mode": "tree,form,calendar",
            "domain": [("lead_id", "=", self.id)],
            "context": {
                "default_partner_id": self.partner_id.id,
                "default_lead_id": self.id,
            },
        }
