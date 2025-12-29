import logging
from odoo import models, fields, api, Command

_logger = logging.getLogger(__name__)


class ProjectTask(models.Model):
    _inherit = "project.task"

    vote_user_ids = fields.Many2many(
        comodel_name="res.users",
        relation="project_task_vote_user_rel",
        column1="task_id",
        column2="user_id",
        string="Voters",
    )
    vote_count = fields.Integer(
        string="Vote Count",
        compute="_compute_vote_count",
        store=True,
        index=True,
    )
    is_roadmap = fields.Boolean(
        string="Show on Roadmap",
        default=False,
        index=True,
    )
    is_user_voted = fields.Boolean(
        compute="_compute_is_user_voted",
    )

    @api.depends("vote_user_ids")
    def _compute_vote_count(self):
        for record in self:
            record.vote_count = len(record.sudo().vote_user_ids)

    @api.depends_context("uid")
    def _compute_is_user_voted(self):
        current_user_id = self.env.user.id
        if not current_user_id or self.env.user._is_public():
            for record in self:
                record.is_user_voted = False
            return
        voted_tasks_ids = (
            self.env["project.task"]
            .sudo()
            .search(
                [("id", "in", self.ids), ("vote_user_ids", "in", [current_user_id])]
            )
            .ids
        )
        for record in self:
            record.is_user_voted = record.id in voted_tasks_ids

    def action_vote(self):
        self.ensure_one()
        if not self.env.user._is_public():
            self.sudo().write({"vote_user_ids": [Command.link(self.env.user.id)]})

    def action_unvote(self):
        self.ensure_one()
        if not self.env.user._is_public():
            self.sudo().write({"vote_user_ids": [Command.unlink(self.env.user.id)]})
