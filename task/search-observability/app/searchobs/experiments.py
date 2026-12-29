"""Experiment assignment for searchobs-v0."""
import hashlib

EXPERIMENTS = ["exp_ranking_v1", "exp_diversity_v1", "exp_recall_v1"]


def _bucket(user_id, experiment_id):
    h = hashlib.md5((str(user_id) + ":" + experiment_id).encode("utf-8")).hexdigest()
    return int(h[:8], 16) % 100


def assign(user_id, experiment_id="exp_ranking_v1"):
    """Return the experiment group name for a user (control/treatment)."""
    b = _bucket(user_id, experiment_id)
    if experiment_id == "exp_recall_v1":
        return "treatment" if b < 30 else "control"
    return "treatment" if b < 50 else "control"


def all_assignments(user_id):
    return {e: assign(user_id, e) for e in EXPERIMENTS}
