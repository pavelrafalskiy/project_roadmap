{
    "name": "Project Roadmap",
    "summary": "Public roadmap with voting system",
    "version": "18.0.1.0.0",
    "category": "Project",
    "website": "https://www.odoo.com",
    "author": "...",
    "license": "LGPL-3",
    "depends": [
        "web",
        "project",
        "website",
        "portal",
    ],
    "data": [
        "security/ir.model.access.csv",
        "security/project_roadmap_security.xml",
        "views/project_task_views.xml",
        "views/roadmap_templates.xml",
        "views/portal_templates.xml",
        "views/website_menu_templates.xml",
        "reports/project_task_reports.xml",
    ],
    "assets": {
        "web.assets_frontend": [
            "project_roadmap/static/src/js/roadmap.js",
        ],
    },
    "installable": True,
    "application": False,
}
