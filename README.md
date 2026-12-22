# Service Appointment (Odoo 17)

An Odoo 17 module to book service appointments, prevent double bookings, and turn a confirmed appointment into a sales quotation.

![Appointment form](docs/form.png)

A second confirmed booking for the same person at the same time is rejected:

![Double booking error](docs/double-booking.png)

A confirmed appointment becomes a quotation in one click:

![Quotation created from an appointment](docs/quotation.png)

## Features

- Services with a duration, price and linked sales product
- Appointment workflow: Draft → Confirmed → Done / Cancelled
- Blocks two overlapping confirmed appointments for the same person
- One-click quotation in the Odoo Sales app
- List, calendar and form views, plus an appointment button on the customer form
- CRM: a "Book Appointment" button and an appointment count on the lead form
- Users see their own appointments; managers see all
- Printable PDF appointment slip
- Small web API: public service list, and appointment creation for logged-in users
- Automated tests for the business rules, access rights, CRM integration and API

## Run it with Docker

Requires Docker Desktop (or Docker Engine with the Compose plugin).

```bash
# 1. Create the database and install the module with demo data
docker compose run --rm odoo odoo -d demo -i service_appointment --stop-after-init

# 2. Start Odoo
docker compose up -d
```

Open http://localhost:8069/web?db=demo and log in with `admin` / `admin`. These credentials and those in `config/odoo.conf` are for local development only.

Screens show times in the browser timezone, while the PDF slip uses the timezone in the user's Odoo preferences. Set it there (for example `Asia/Kolkata`) so both match.

After changing code, stop Odoo, update the module and start again:

```bash
docker compose stop odoo
docker compose run --rm odoo odoo -d demo -u service_appointment --stop-after-init
docker compose up -d
```

## Book from a CRM lead

1. Open a lead or opportunity in the CRM app and set its customer.
2. Click **Book Appointment**. The new appointment opens with the customer and lead filled in.
3. The **Appointments** button on the lead lists the bookings made for it.

Without a customer, the button shows an error message. Odoo hides the customer field on a lead that has none, so convert it to an opportunity first. Sales users without appointment access can still open leads; they do not see these buttons.

## Run the tests

```bash
docker compose run --rm odoo odoo -d test_db -i service_appointment --test-tags /service_appointment --stop-after-init
```

This works for a new `test_db`. To run the tests again on the same database, use `-u` instead of `-i`.

## API

| Method | URL | Access |
| --- | --- | --- |
| GET | `/api/service_appointment/services` | Public |
| POST (JSON-RPC) | `/api/service_appointment/appointments` | Logged-in user |

POST body (`start` is in UTC):

```json
{
  "jsonrpc": "2.0",
  "method": "call",
  "params": {"service_id": 1, "partner_id": 10, "start": "2030-01-01 10:00:00"}
}
```

## Structure

```text
addons/service_appointment/
├── controllers/   Web API
├── data/          Reference number sequence
├── demo/          Sample records
├── models/        Business logic
├── report/        PDF slip
├── security/      Groups, access rights, record rules
├── tests/         Automated tests
└── views/         List, form, calendar, search, menus
```

## License

LGPL-3
