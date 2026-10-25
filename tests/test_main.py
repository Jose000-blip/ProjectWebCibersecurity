from fastapi.testclient import TestClient
from app.main import app
import os
import pytest

client = TestClient(app)



# CONFIGURACIÓN (Fixtures)

@pytest.fixture(autouse=True)
def limpiar_archivos_csv():
    """
    Este 'fixture' se ejecuta automáticamente antes de cada prueba.
    Elimina los archivos CSV de prueba para que cada test inicie desde cero.
    """
    archivos_prueba = ["informacion.csv", "casos.csv"]
    for archivo in archivos_prueba:
        if os.path.exists(archivo):
            os.remove(archivo)
    yield  # Aquí se ejecuta la prueba


# PRUEBAS GENERALES

def test_raiz():
    response = client.get("/")
    assert response.status_code == 200
    assert "CSV" in response.json()["mensaje"]


# PRUEBAS: MÓDULO INFORMATIVO

def test_crear_informacion():
    payload = {
        "titulo": "Ransomware",
        "descripcion": "Secuestro de datos",
        "categoria": "ataques"
    }
    response = client.post("/informacion/", json=payload)
    assert response.status_code == 200
    datos = response.json()
    assert datos["titulo"] == "Ransomware"
    assert datos["id"] == 1


def test_leer_informacion_por_categoria():
    # 1. Insertamos un dato de prueba
    client.post("/informacion/", json={"titulo": "Nmap", "descripcion": "Escáner", "categoria": "herramientas"})

    # 2. Consultamos la categoría correcta
    response = client.get("/informacion/herramientas")
    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["titulo"] == "Nmap"


def test_leer_categoria_inexistente():
    # Al buscar una categoría vacía, el sistema debe devolver un Error 404 (Not Found)
    response = client.get("/informacion/categoria_falsa")
    assert response.status_code == 404
    assert response.json()["detail"] == "Categoría sin datos o no encontrada."


# PRUEBAS: MÓDULO DE COMUNIDAD E IA

def test_crear_caso_con_etiqueta_phishing():
    # Mandamos la palabra 'correo' en la experiencia para probar la lógica de IA
    payload = {
        "usuario": "Jose_Admin",
        "titulo": "Mensaje extraño del banco",
        "experiencia": "Recibí un correo falso pidiendo mi contraseña."
    }
    response = client.post("/comunidad/casos", json=payload)

    assert response.status_code == 200
    datos = response.json()
    assert datos["usuario"] == "Jose_Admin"
    # Verificamos que el sistema detectó la palabra clave y asignó la etiqueta
    assert "Phishing" in datos["etiquetas_ia"]


def test_crear_caso_sin_etiqueta():
    # Mandamos un texto sin la palabra clave
    payload = {
        "usuario": "Ana_Dev",
        "titulo": "Duda sobre antivirus",
        "experiencia": "Qué antivirus me recomiendan para Windows?"
    }
    response = client.post("/comunidad/casos", json=payload)

    assert response.status_code == 200
    assert response.json()["etiquetas_ia"] == ""


def test_listar_multiples_casos():
    # Insertamos dos casos
    client.post("/comunidad/casos", json={"usuario": "User1", "titulo": "T1", "experiencia": "Exp 1"})
    client.post("/comunidad/casos", json={"usuario": "User2", "titulo": "T2", "experiencia": "Exp 2"})

    response = client.get("/comunidad/casos")
    assert response.status_code == 200
    assert len(response.json()) == 2