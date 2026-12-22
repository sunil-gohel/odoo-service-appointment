from odoo import _, http
from odoo.exceptions import ValidationError
from odoo.fields import Datetime
from odoo.http import request


class ServiceAppointmentApi(http.Controller):
    @http.route(
        "/api/service_appointment/services", type="http", auth="public", methods=["GET"]
    )
    def list_services(self):
        """Public price list. sudo() is needed because visitors have no access
        rights, so only safe fields are returned."""
        services = request.env["service.type"].sudo().search([])
        return request.make_json_response(
            [
                {
                    "id": service.id,
                    "name": service.name,
                    "duration_hours": service.duration,
                    "price": service.price,
                    "currency": service.currency_id.name,
                }
                for service in services
            ]
        )

    @http.route(
        "/api/service_appointment/appointments", type="json", auth="user", methods=["POST"]
    )
    def create_appointment(self, service_id, partner_id, start):
        """Create a draft appointment (JSON-RPC, logged-in users only).

        ``start`` is a UTC string: "YYYY-MM-DD HH:MM:SS". There is no sudo()
        here, so the normal access rights of the user apply.
        """
        try:
            start_datetime = Datetime.to_datetime(start)
        except ValueError as error:
            raise ValidationError(_("start must be YYYY-MM-DD HH:MM:SS (UTC).")) from error
        appointment = request.env["service.appointment"].create(
            {
                "service_id": service_id,
                "partner_id": partner_id,
                "start_datetime": start_datetime,
            }
        )
        return {
            "id": appointment.id,
            "reference": appointment.name,
            "state": appointment.state,
            "end": Datetime.to_string(appointment.end_datetime),
        }
