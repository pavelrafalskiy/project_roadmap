import logging
from odoo import http, fields
from odoo.http import request
from odoo.addons.web.controllers.session import Session
from odoo.addons.portal.controllers.portal import pager as portal_pager

_logger = logging.getLogger(__name__)


class RoadmapController(http.Controller):

    @http.route("/", type="http", auth="public", website=True)
    def index(self, **kw):
        return request.redirect("/my/home")

    @http.route(["/roadmap", "/roadmap/page/<int:page>"], type="http", auth="public", website=True)
    def roadmap_page(self, page=1, search="", **kwargs):
        domain = [("is_roadmap", "=", True)]
        if search:
            domain += [("name", "ilike", search)]

        task_obj = request.env["project.task"].sudo()
        total = task_obj.search_count(domain)

        pager = portal_pager(
            url="/roadmap",
            total=total,
            page=page,
            step=9,
            url_args={'search': search} if search else {}
        )

        tasks = task_obj.search(
            domain,
            order="id desc",
            limit=9,
            offset=pager['offset']
        )

        return request.render(
            "project_roadmap.roadmap_page_template",
            {
                "tasks": tasks.sudo(),
                "search": search,
                "pager": pager,
            },
        )

    @http.route(
        ["/roadmap/feature/<string:slug_name>"],
        type="http",
        auth="public",
        website=True,
    )
    def roadmap_detail(self, slug_name, **kwargs):
        try:
            task_id = int(slug_name.split('-')[-1])
        except (ValueError, IndexError):
            return request.redirect("/roadmap")

        task = request.env["project.task"].sudo().browse(task_id)

        if not task.exists():
            return request.redirect("/roadmap")

        is_manager = request.env.user.has_group('project.group_project_manager')

        if not task.is_roadmap and not is_manager:
            _logger.info("Access denied to task %s: redirecting to roadmap", task_id)
            return request.redirect("/roadmap")

        all_task_ids = (
            request.env["project.task"]
            .sudo()
            .search([("is_roadmap", "=", True)], order="id desc")
            .ids
        )

        try:
            current_index = all_task_ids.index(task.id)
        except ValueError:
            current_index = -1

        prev_record_url = False
        next_record_url = False

        if current_index > 0:
            prev_id = all_task_ids[current_index - 1]
            prev_record_url = f"/roadmap/feature/{prev_id}"

        if current_index != -1 and current_index < len(all_task_ids) - 1:
            next_id = all_task_ids[current_index + 1]
            next_record_url = f"/roadmap/feature/{next_id}"

        return request.render(
            "project_roadmap.roadmap_detail_template",
            {
                "task": task.sudo(),
                "prev_record": prev_record_url,
                "next_record": next_record_url,
            },
        )

    @http.route(["/roadmap/vote/json"], type="json", auth="public", methods=['POST'], website=True)
    def roadmap_vote_json(self, task_id=None, action=None, **kwargs):
        if not task_id or not action:
            return {"error": "missing_parameters"}

        if request.env.user._is_public():
            return {"error": "authentication_required"}

        task = request.env["project.task"].sudo().browse(int(task_id))
        if not task.exists() or not task.is_roadmap:
            return {"error": "task_not_found"}

        if action == "vote":
            task.action_vote()
        elif action == "unvote":
            task.action_unvote()

        return {
            "success": True,
            "vote_count": task.vote_count,
            "is_user_voted": task.is_user_voted,
        }

    @http.route(
        ['/roadmap/task/download/<model("project.task"):task>'],
        type="http",
        auth="user",
        website=True,
    )
    def roadmap_task_download_pdf(self, task):
        if not task.sudo().is_roadmap:
            return request.not_found()
        report_data = {
            "print_date": fields.Date.today().strftime("%d.%m.%Y"),
            "printed_by": request.env.user.name,
        }
        pdf, _ = (
            request.env["ir.actions.report"]
            .sudo()
            .with_context(request.env.context)
            ._render_qweb_pdf(
                "project_roadmap.action_report_roadmap_task",
                [task.id],
                data=report_data,
            )
        )
        pdfhttpheaders = [
            ("Content-Type", "application/pdf"),
            ("Content-Length", len(pdf)),
            ("Content-Disposition", f'attachment; filename="Roadmap_{task.name}.pdf"'),
        ]
        return request.make_response(pdf, headers=pdfhttpheaders)


class RoadmapSession(Session):

    @http.route()
    def logout(self, redirect="/"):
        referrer = request.httprequest.referrer
        super().logout(redirect=redirect)
        if referrer:
            if "/roadmap" in referrer:
                return request.redirect(referrer)
            if "/my" in referrer:
                return request.redirect("/web/login?redirect=%s" % referrer)
        return request.redirect("/")
