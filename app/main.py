from datetime import datetime, timezone
from flask import Blueprint, request
from . import db  #импортирование времени, часвого пояса, блюпринтов и заросов

bp = Blueprint("main", __name__)

class Visit(db.Model):
    __tablename__ = "visits"

    id = db.Column(db.Integer, primary_key=True)
    timestamp = db.Column(db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))
    client_ip = db.Column(db.String(45), nullable=False)

# Маршрут запроса GET > Http/200OK
@bp.route("/hello", methods=["GET"])
def hello():
    now = datetime.now(timezone.utc)
    client_ip = request.remote_addr or "unknown"
    # Клиент айпи, запрашиваемый адрес или неизвественый адрес.

    visit = Visit(timestamp=now, client_ip=client_ip)
    db.session.add(visit)
    db.session.commit()

    return "Hello", 200
    # Если время совпадает с реальным, и клиентский айпи совпадает с заданным, то http вернет ответ 200 ОК