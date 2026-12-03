import pytest
from app import create_app, db
from app.models import User, Producto
from config import TestConfig


@pytest.fixture
def app(tmp_path):
    app = create_app(TestConfig)
    app.config["UPLOAD_FOLDER"] = str(tmp_path)  # carpeta aislada por test
    with app.app_context():
        db.drop_all()
        db.create_all()
        a = User(username="admin", nombre="Admin", rol="admin"); a.set_password("Admin123!")
        c1 = User(username="ana", nombre="Ana", rol="cliente"); c1.set_password("ana12345")
        c2 = User(username="beto", nombre="Beto", rol="cliente"); c2.set_password("beto1234")
        db.session.add_all([a, c1, c2, Producto(nombre="Sillas", tipo="unidad", precio=2.5)])
        db.session.commit()
    return app


@pytest.fixture
def client(app):
    return app.test_client()
