import logging
from odoo import http
from odoo.http import request
from odoo.addons.portal.controllers.portal import CustomerPortal, pager as portal_pager

_logger = logging.getLogger(__name__)


class RoadmapCustomerPortal(CustomerPortal):

    def _prepare_home_portal_values(self, counters):
        values = super()._prepare_home_portal_values(counters)
        vote_count = (
            request.env["project.task"]
            .sudo()
            .search_count([("vote_user_ids", "in", request.env.user.id)])
        )
        values["vote_count"] = vote_count
        return values

    @http.route(
        ["/my/votes", "/my/votes/page/<int:page>"],
        type="http",
        auth="user",
        website=True,
    )
    def portal_my_votes(self, page=1, sortby=None, voted_only=None):
        values = self._prepare_portal_layout_values()
        ProjectTaskSudo = request.env["project.task"].sudo()

        searchbar_sortings = {
            "votes": {"label": "Most Voted", "order": "vote_count desc, id desc"},
            "new": {"label": "Newest", "order": "create_date desc"},
            "name": {"label": "Name", "order": "name asc"},
        }
        if not sortby or sortby not in searchbar_sortings:
            sortby = "votes"
        order = searchbar_sortings[sortby]["order"]

        voted_only = "1" if str(voted_only) == "1" else None

        domain = [("is_roadmap", "=", True)]
        if voted_only == "1":
            domain.append(("vote_user_ids", "in", [request.env.user.id]))

        task_count = ProjectTaskSudo.search_count(domain)

        url_args = {"sortby": sortby}
        if voted_only:
            url_args["voted_only"] = voted_only

        pager = portal_pager(
            url="/my/votes",
            url_args=url_args,
            total=task_count,
            page=page,
            step=10,
        )

        tasks = ProjectTaskSudo.search(
            domain, order=order, limit=10, offset=pager["offset"]
        )

        values.update(
            {
                "votes": tasks,
                "page_name": "votes",
                "default_url": "/my/votes",
                "pager": pager,
                "searchbar_sortings": searchbar_sortings,
                "sortby": sortby,
                "voted_only": voted_only,
                "task_count": task_count,
            }
        )
        return request.render("project_roadmap.portal_my_votes", values)

    @http.route(["/my/profile"], type="http", auth="user", website=True)
    def portal_my_profile(self):
        values = self._prepare_portal_layout_values()
        project_task_sudo = request.env["project.task"].sudo()
        user = request.env.user

        domain = [("is_roadmap", "=", True)]
        total_roadmap_count = project_task_sudo.search_count(domain)
        user_voted_count = project_task_sudo.search_count(
            domain + [("vote_user_ids", "in", [user.id])]
        )

        influence_rate = 0
        if total_roadmap_count > 0:
            influence_rate = round((user_voted_count / total_roadmap_count) * 100, 1)

        values.update(
            {
                "page_name": "profile",
                "total_roadmap_count": total_roadmap_count,
                "user_voted_count": user_voted_count,
                "influence_rate": influence_rate,
            }
        )
        return request.render("project_roadmap.portal_my_profile", values)
