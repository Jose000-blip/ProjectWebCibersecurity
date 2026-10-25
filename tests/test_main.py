from fastapi.testclient import TestClient
from app.main import app
import os

client = TestClient(app)


def test_raiz():
    response = client.get("/")
    assert response.status_code == 200
    assert "CSV" in response.json()["mensaje"]


def test_crear_y_leer_informacion():
    # Eliminamos el CSV si existe para probar desde cero
    if os.path.exists("informacion.csv"):
        os.remove("informacion.csv")

    # Prueba POST (Crear CRUD)
    payload = {"titulo": "DDoS", "descripcion": "Ataque de denegación", "categoria": "ataques"}
    post_req = client.post("/informacion/", json=payload)
    assert post_req.status_code == 200
    assert post_req.json()["titulo"] == "DDoS"

    # Prueba GET (Leer CRUD)
    get_req = client.get("/informacion/ataques")
    assert get_req.status_code == 200
    assert len(get_req.json()) > 0