{
    "name": "Service Appointment",
    "version": "17.0.1.1.0",
    "category": "Services/Appointment",
    "summary": "Book service appointments and turn them into sales quotations",
    "author": "Sunil Gohel",
    "license": "LGPL-3",
    "depends": ["mail", "sale_management", "crm"],
    # Order matters: groups first, then access rights, then data and views.
    "data": [
        "security/security.xml",
        "security/ir.model.access.csv",
        "data/ir_sequence_data.xml",
        "report/appointment_report.xml",
        "views/service_type_views.xml",
        "views/service_appointment_views.xml",
        "views/res_partner_views.xml",
        "views/crm_lead_views.xml",
        "views/menus.xml",
    ],
    "demo": ["demo/demo_data.xml"],
    "application": True,
    "installable": True,
}
