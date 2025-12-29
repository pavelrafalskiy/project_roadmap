import publicWidget from "@web/legacy/js/public/public_widget";
import { rpc } from "@web/core/network/rpc";

publicWidget.registry.RoadmapVote = publicWidget.Widget.extend({
    selector: '.o_roadmap_vote_container',
    events: {
        'click .js_vote_btn': '_onVoteClick', 'change .js_voted_only_filter': '_onFilterChange',
    },

    async start() {
        await this._super(...arguments);
        this.notification = this.bindService("notification");
        await this._checkPendingVote();
    },

    _onFilterChange(ev) {
        const input = ev.currentTarget;
        const isChecked = input.checked ? '1' : '0';
        const sortby = input.dataset.sortby || 'name';
        window.location.href = `/my/votes?sortby=${sortby}&voted_only=${isChecked}`;
    },

    async _checkPendingVote() {
        const pending = localStorage.getItem('pending_vote');
        if (!pending) return;

        const { taskId, action } = JSON.parse(pending);
        localStorage.removeItem('pending_vote');

        try {
            const result = await rpc('/roadmap/vote/json', {
                task_id: parseInt(taskId),
                action: action,
            });

            if (result && result.success) {
                const btn = this.el.querySelector(`.js_vote_btn[data-task-id="${taskId}"]`);
                if (btn) {
                    this._updateUI(btn, result);
                    const msg = action === 'vote' ? 'Vote recorded!' : 'Vote revoked!';
                    const type = action === 'vote' ? 'success' : 'danger';
                    this._notify(msg, type);
                }
            }
        } catch (error) {
            this._notify('Connection error. Your pending vote was not saved.', 'danger');
        }
    },

    async _onVoteClick(ev) {
        ev.preventDefault();
        const btn = ev.currentTarget;
        const taskId = btn.dataset.taskId;
        const action = btn.dataset.action;

        if (!taskId) return;

        try {
            const result = await rpc('/roadmap/vote/json', {
                task_id: parseInt(taskId),
                action: action,
            });

            if (result && result.error === "authentication_required") {
                localStorage.setItem('pending_vote', JSON.stringify({ taskId, action }));
                const url = new URL(window.location.href);
                window.location.href = `/web/login?redirect=${encodeURIComponent(url.pathname + url.search)}`;
                return;
            }

            if (result && result.success) {
                this._updateUI(btn, result);

                const msg = action === 'vote' ? 'Success! Vote added.' : 'Success! Vote removed.';
                const type = action === 'vote' ? 'success' : 'danger';

                this._notify(msg, type);
            }
        } catch (error) {
            this._notify('Server is unreachable. Please check your connection.', 'danger');
        }
    },

    _updateUI(btn, data) {
        const container = btn.closest('.o_roadmap_vote_container');
        const countLabels = container.querySelectorAll('.js_vote_count');
        const votedBadge = container.querySelector('.js_voted_badge');

        countLabels.forEach(label => {
            label.textContent = data.vote_count;
        });

        if (data.is_user_voted) {
            btn.textContent = 'Revoke Vote';
            btn.classList.replace('btn-primary', 'btn-danger');
            btn.dataset.action = 'unvote';
            if (votedBadge) votedBadge.classList.remove('d-none');
            if (container.tagName === 'TR') container.classList.add('bg-light');
        } else {
            btn.textContent = 'Vote for this';
            btn.classList.replace('btn-danger', 'btn-primary');
            btn.dataset.action = 'vote';
            if (votedBadge) votedBadge.classList.add('d-none');
            if (container.tagName === 'TR') container.classList.remove('bg-light');
        }
    },

    _notify(message, type = 'success') {
        this.notification.add(message, {
            type: type,
            sticky: false,
            className: 'p-3',
        });
    }
});