from odoo import fields, models


class ServiceType(models.Model):
    _name = "service.type"
    _description = "Service Type"
    _order = "name"

    name = fields.Char(required=True)
    active = fields.Boolean(default=True)
    description = fields.Text()
    duration = fields.Float(string="Duration (Hours)", default=1.0, required=True)
    company_id = fields.Many2one(
        "res.company", default=lambda self: self.env.company, required=True
    )
    currency_id = fields.Many2one(related="company_id.currency_id")
    price = fields.Monetary(required=True)
    product_id = fields.Many2one(
        "product.product",
        string="Sales Product",
        domain="[('type', '=', 'service'), ('sale_ok', '=', True)]",
        help="Product used on the quotation created from an appointment.",
    )

    _sql_constraints = [
        ("duration_positive", "CHECK(duration > 0)", "Duration must be greater than zero."),
        ("price_not_negative", "CHECK(price >= 0)", "Price cannot be negative."),
    ]
