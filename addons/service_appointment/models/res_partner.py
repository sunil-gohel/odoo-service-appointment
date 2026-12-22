from odoo import _, fields, models


class ResPartner(models.Model):
    _inherit = "res.partner"

    service_appointment_ids = fields.One2many(
        "service.appointment",
        "partner_id",
        string="Appointments",
        groups="service_appointment.group_user",
    )
    service_appointment_count = fields.Integer(
        compute="_compute_service_appointment_count",
        groups="service_appointment.group_user",
    )

    def _compute_service_appointment_count(self):
        # One grouped query for all partners, instead of one query per partner.
        counts = dict(
            self.env["service.appointment"]._read_group(
                [("partner_id", "in", self.ids)], ["partner_id"], ["__count"]
            )
        )
        for partner in self:
            partner.service_appointment_count = counts.get(partner, 0)

    def action_view_service_appointments(self):
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "name": _("Appointments"),
            "res_model": "service.appointment",
            "view_mode": "tree,form,calendar",
            "domain": [("partner_id", "=", self.id)],
            "context": {"default_partner_id": self.id},
        }
