from datetime import timedelta

from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError


class ServiceAppointment(models.Model):
    _name = "service.appointment"
    _description = "Service Appointment"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _order = "start_datetime desc, id desc"

    name = fields.Char(string="Reference", default="New", readonly=True, copy=False)
    partner_id = fields.Many2one(
        "res.partner", string="Customer", required=True, tracking=True
    )
    lead_id = fields.Many2one("crm.lead", string="Lead", index=True)
    service_id = fields.Many2one("service.type", required=True, tracking=True)
    user_id = fields.Many2one(
        "res.users",
        string="Assigned To",
        required=True,
        default=lambda self: self.env.user,
        tracking=True,
    )
    start_datetime = fields.Datetime(string="Start", required=True, tracking=True)
    # Filled from the service, but still editable on the appointment.
    duration = fields.Float(
        string="Duration (Hours)",
        compute="_compute_from_service",
        store=True,
        readonly=False,
    )
    price = fields.Monetary(
        compute="_compute_from_service", store=True, readonly=False
    )
    end_datetime = fields.Datetime(
        string="End", compute="_compute_end_datetime", store=True
    )
    company_id = fields.Many2one(related="service_id.company_id", store=True)
    currency_id = fields.Many2one(related="company_id.currency_id")
    state = fields.Selection(
        [
            ("draft", "Draft"),
            ("confirmed", "Confirmed"),
            ("done", "Done"),
            ("cancelled", "Cancelled"),
        ],
        default="draft",
        required=True,
        readonly=True,
        copy=False,
        tracking=True,
    )
    sale_order_id = fields.Many2one(
        "sale.order", string="Quotation", readonly=True, copy=False
    )
    note = fields.Text()

    _sql_constraints = [
        ("duration_positive", "CHECK(duration > 0)", "Duration must be greater than zero."),
    ]

    # ---------------------------------------------------------------- computes
    @api.depends("service_id")
    def _compute_from_service(self):
        for appointment in self:
            appointment.duration = appointment.service_id.duration
            appointment.price = appointment.service_id.price

    @api.depends("start_datetime", "duration")
    def _compute_end_datetime(self):
        for appointment in self:
            if appointment.start_datetime:
                appointment.end_datetime = appointment.start_datetime + timedelta(
                    hours=appointment.duration
                )
            else:
                appointment.end_datetime = False

    # ------------------------------------------------------------- constraints
    @api.constrains("user_id", "start_datetime", "end_datetime", "state")
    def _check_overlap(self):
        """One person cannot have two confirmed appointments at the same time."""
        for appointment in self.filtered(lambda a: a.state == "confirmed"):
            clash = self.search(
                [
                    ("id", "!=", appointment.id),
                    ("user_id", "=", appointment.user_id.id),
                    ("state", "=", "confirmed"),
                    ("start_datetime", "<", appointment.end_datetime),
                    ("end_datetime", ">", appointment.start_datetime),
                ],
                limit=1,
            )
            if clash:
                raise ValidationError(
                    _(
                        "%(user)s is already booked at this time (%(reference)s).",
                        user=appointment.user_id.name,
                        reference=clash.name,
                    )
                )

    # -------------------------------------------------------------------- CRUD
    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get("name", "New") == "New":
                vals["name"] = (
                    self.env["ir.sequence"].next_by_code("service.appointment") or "New"
                )
        return super().create(vals_list)

    @api.ondelete(at_uninstall=False)
    def _unlink_only_draft_or_cancelled(self):
        if any(a.state in ("confirmed", "done") for a in self):
            raise UserError(_("Cancel the appointment before deleting it."))

    # ----------------------------------------------------------------- buttons
    def _move_to(self, new_state, allowed):
        """Change state only when the current state allows it."""
        if any(appointment.state not in allowed for appointment in self):
            raise UserError(_("This action is not allowed in the current state."))
        self.write({"state": new_state})

    def action_confirm(self):
        self._move_to("confirmed", allowed=("draft",))

    def action_done(self):
        self._move_to("done", allowed=("confirmed",))

    def action_cancel(self):
        self._move_to("cancelled", allowed=("draft", "confirmed"))

    def action_reset_to_draft(self):
        self._move_to("draft", allowed=("cancelled",))

    def action_create_quotation(self):
        """Create one quotation for the appointment, then open it."""
        self.ensure_one()
        if self.state not in ("confirmed", "done"):
            raise UserError(_("Confirm the appointment before creating a quotation."))
        if not self.sale_order_id:
            product = self.service_id.product_id
            if not product:
                raise UserError(
                    _("Set a Sales Product on the service '%s' first.", self.service_id.name)
                )
            self.sale_order_id = self.env["sale.order"].create(
                {
                    "partner_id": self.partner_id.id,
                    "company_id": self.company_id.id,
                    "user_id": self.user_id.id,
                    "origin": self.name,
                    "order_line": [
                        fields.Command.create(
                            {
                                "product_id": product.id,
                                "product_uom_qty": 1,
                                "price_unit": self.price,
                            }
                        )
                    ],
                }
            )
        return self.action_view_quotation()

    def action_view_quotation(self):
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "res_model": "sale.order",
            "res_id": self.sale_order_id.id,
            "view_mode": "form",
        }
