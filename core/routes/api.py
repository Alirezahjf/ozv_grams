from flask import Blueprint, jsonify
from flask_login import login_required, current_user

from core.auth import not_banned

api_bp = Blueprint("api", __name__)


@api_bp.route("/me")
@login_required
@not_banned
def me():
    return jsonify({
        "id": current_user.id,
        "username": current_user.username,
        "coins": current_user.coins,
        "is_admin": current_user.is_admin
    })