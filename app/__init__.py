import os # импортирование библиотеки, для работы скрипта с ос
from flask import Flask 
from flask_sqlalchemy import SQLAlchemy
from dotenv import load_dotenv # 2,3,4 строки импортирование 

load_dotenv()

db = SQLAlchemy()

def create_app():
    app = Flask(__name__)

    # подключение переменных
    db_host = os.getenv("DB_HOST", "localhost")
    db_port = os.getenv("DB_PORT", "5432")
    db_name = os.getenv("DB_NAME", "visit_db")
    db_user = os.getenv("DB_USER", "app")
    db_password = os.getenv("DB_PASSWORD", "vikafot")

    database_uri = (
    f"postgresql://{db_user}:{db_password}@{db_host}:{db_port}/{db_name}"
    )

    app.config["SQLALCHEMY_DATABASE_URI"] = database_uri
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

    db.init_app(app)

    # подключение в блю принтам
    from .main import bp as main_bp
    app.register_blueprint(main_bp)

    #создание таблицы visits
    with app.app_context():
        db.create_all()

    return app