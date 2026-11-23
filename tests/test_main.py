import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import app
from app.models.entities import CasoUsuarioDB, DatasetAmenazaDB, InfoItemDB, SolucionDB

TEST_ENGINE = create_engine(
    "sqlite://",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestSession = sessionmaker(bind=TEST_ENGINE, autoflush=False, expire_on_commit=False)


def override_get_db():
    with TestSession() as session:
        yield session


app.dependency_overrides[get_db] = override_get_db
client = TestClient(app)
HTML = {"Accept": "text/html"}
JSON = {"Accept": "application/json"}


@pytest.fixture(autouse=True)
def clean_database():
    Base.metadata.create_all(TEST_ENGINE)
    with TestSession() as db:
        for model in (SolucionDB, CasoUsuarioDB, InfoItemDB, DatasetAmenazaDB):
            db.query(model).delete()
        db.commit()
    yield


def crear_caso(texto="Un correo con enlace sospechoso solicita credenciales.", **extra):
    return client.post(
        "/comunidad/casos",
        json={"usuario": "Analista", "titulo": "Reporte de prueba", "experiencia": texto, **extra},
    )


def test_root_html_y_json():
    response = client.get("/", headers=JSON)
    assert response.status_code == 200
    assert "SQLAlchemy" in response.json()["persistencia"]
    html = client.get("/", headers=HTML)
    assert html.status_code == 200
    assert "text/html" in html.headers["content-type"]
    assert "<main" in html.text and "youtube-nocookie.com/embed/UuuAlP7ay6U" in html.text


def test_persistencia_relacional_y_relacion_uno_a_muchos():
    caso = crear_caso().json()
    solucion = client.post(
        "/comunidad/soluciones",
        json={"id_caso": caso["id"], "usuario": "SOC", "consejo_o_solucion": "Verificar el dominio oficial."},
    ).json()
    with TestSession() as db:
        saved = db.scalar(select(CasoUsuarioDB).where(CasoUsuarioDB.id == caso["id"]))
        assert saved.titulo == "Reporte de prueba"
        assert saved.soluciones[0].id == solucion["id"]


def test_clasificacion_y_validacion_de_incidente():
    cases = [
        ("El banco bloqueó una transferencia desde una tarjeta.", "Fraude Financiero"),
        ("El archivo adjunto instaló ransomware y cifró los datos.", "Malware / Ransomware"),
        ("Una llamada urgente pide mi clave.", "Ingeniería Social"),
        ("Mi equipo muestra una alerta desconocida.", "Amenaza Genérica"),
    ]
    for texto, expected in cases:
        result = crear_caso(texto).json()
        assert expected in result["etiquetas_ia"]
    analysis = client.post(
        "/ia/analizar-incidente",
        json={"experiencia_usuario": "Recibí correo con enlace extraño y adjunto con ransomware."},
    )
    assert analysis.status_code == 200
    assert {"Phishing", "Malware / Ransomware"} <= set(analysis.json()["etiquetas_detectadas"])
    assert "T1566" in " ".join(analysis.json()["tecnicas_mitre"])
    assert "NIST" in analysis.json()["marco_nist"]
    assert analysis.json()["severidad"] == "Alta"
    assert "NIST CSF 2.0" in analysis.json()["fuente_sugerida"]


def test_busqueda_paginacion_y_soft_delete_del_caso():
    ids = []
    for i in range(5):
        ids.append(crear_caso(f"Evento de seguridad número {i} con troyano.").json()["id"])
    page = client.get("/comunidad/casos?palabra_clave=troyano&skip=2&limit=2", headers=JSON)
    assert len(page.json()) == 2
    assert page.json()[0]["id"] == ids[2]
    target_id = ids[0]
    deleted = client.delete(f"/comunidad/casos/{target_id}")
    assert "desactivado" in deleted.json()["mensaje"]
    assert all(c["id"] != target_id for c in client.get("/comunidad/casos").json())
    history = client.get("/comunidad/casos?historico=true")
    assert len(history.json()) == 1
    assert history.json()[0]["estado"] == "Inactivo"
    history_html = client.get("/comunidad/casos?estado=Inactivo", headers=HTML)
    assert "CASE-" in history_html.text and "INACTIVO" in history_html.text
    with TestSession() as db:
        assert db.get(CasoUsuarioDB, target_id).estado == "Inactivo"


def test_soluciones_voto_y_borrado_logico():
    case = crear_caso().json()
    response = client.post(
        "/comunidad/soluciones",
        json={"id_caso": case["id"], "usuario": "Experta", "consejo_o_solucion": "Bloquea al remitente."},
    )
    solution_id = response.json()["id"]
    assert response.json()["votos_utiles"] == 0
    assert client.patch(f"/comunidad/soluciones/{solution_id}/votar").json()["solucion"]["votos_utiles"] == 1
    assert "desactivada" in client.delete(f"/comunidad/soluciones/{solution_id}").json()["mensaje"]
    assert client.get(f"/comunidad/casos/{case['id']}/soluciones").json() == []
    with TestSession() as db:
        assert db.get(SolucionDB, solution_id).estado == "Inactivo"


def test_informacion_categoria_y_borrado_fisico():
    created = client.post(
        "/informacion/",
        json={"titulo": "Protección de MFA", "descripcion": "Usa autenticación resistente al phishing.", "categoria": "defensas"},
    ).json()
    assert client.get("/informacion/defensas").json()[0]["id"] == created["id"]
    assert client.delete(f"/informacion/{created['id']}").status_code == 200
    with TestSession() as db:
        assert db.get(InfoItemDB, created["id"]) is None
    assert client.get("/informacion/otra").status_code == 404


def test_negociacion_html_form_y_busqueda_global():
    created = client.post(
        "/comunidad/casos",
        data={"usuario": "Navegante", "titulo": "Intento de phishing", "experiencia": "Mensaje sospechoso de correo con enlace."},
        headers=HTML,
        follow_redirects=False,
    )
    assert created.status_code == 303
    assert created.headers["location"] == "/comunidad"
    page = client.get("/comunidad/casos?palabra_clave=phishing", headers=HTML)
    assert "text/html" in page.headers["content-type"]
    assert "Intento de phishing" in page.text
    search = client.get("/buscar?q=phishing", headers=HTML)
    assert "Intento de phishing" in search.text
    case = client.get("/comunidad/casos?palabra_clave=phishing").json()[0]
    client.post(
        "/comunidad/soluciones",
        json={"id_caso": case["id"], "usuario": "SOC", "consejo_o_solucion": "Verifica el dominio del remitente."},
    )
    json_results = client.get("/buscar?q=dominio", headers=JSON).json()
    assert json_results["soluciones"][0]["id_caso"] == case["id"]
    html_solutions = client.get("/buscar?q=dominio", headers=HTML)
    assert "Verifica el dominio del remitente." in html_solutions.text
    info = client.post(
        "/informacion/",
        data={"titulo": "Guía de defensa", "descripcion": "Aplicar MFA y filtrar correos maliciosos.", "categoria": "defensas"},
        headers=HTML,
        follow_redirects=False,
    )
    assert info.status_code == 303


def test_carga_de_imagen_valida_y_rechazo_de_tipo_y_tamano(tmp_path, monkeypatch):
    import app.routers.comunidad as comunidad_router

    monkeypatch.setattr(comunidad_router, "UPLOAD_DIR", tmp_path)
    png = b"\x89PNG\r\n\x1a\n" + b"contenido"
    response = client.post(
        "/comunidad/casos",
        data={"usuario": "Upload", "titulo": "Caso con imagen", "experiencia": "La evidencia es una imagen PNG."},
        files={"imagen_evidencia": ("evidencia.png", png, "image/png")},
        headers=JSON,
    )
    assert response.status_code == 200
    assert response.json()["imagen_evidencia"].startswith("/static/uploads/")
    wrong_extension = client.post(
        "/comunidad/casos",
        data={"usuario": "Upload", "titulo": "Extensión inválida", "experiencia": "La extensión no corresponde."},
        files={"imagen_evidencia": ("evidencia.txt", png, "image/png")},
        headers=JSON,
    )
    assert wrong_extension.status_code == 422
    invalid_type = client.post(
        "/comunidad/casos",
        data={"usuario": "Upload", "titulo": "Tipo inválido", "experiencia": "La carga no es imagen."},
        files={"imagen_evidencia": ("evidencia.txt", b"texto", "text/plain")},
        headers=JSON,
    )
    assert invalid_type.status_code == 422
    too_large = client.post(
        "/comunidad/casos",
        data={"usuario": "Upload", "titulo": "Archivo excesivo", "experiencia": "Esta imagen supera el tamaño máximo."},
        files={"imagen_evidencia": ("evidencia.png", b"\x89PNG\r\n\x1a\n" + b"x" * (5 * 1024 * 1024), "image/png")},
        headers=JSON,
    )
    assert too_large.status_code == 422


def test_dashboard_contraste_y_pagina_html():
    crear_caso().raise_for_status()
    with TestSession() as db:
        db.add(
            DatasetAmenazaDB(
                anio=2024, tipo_amenaza="Phishing", sector_afectado="Finanzas",
                incidentes_reportados=100, costo_promedio_usd=25000, fuente="Verizon DBIR",
            )
        )
        db.commit()
    stats = client.get("/estadisticas/", headers=JSON).json()
    assert stats["resumen_general"]["total_casos_reportados"] == 1
    assert stats["contraste_dataset"]["porcentaje_coincidencia"] == 100
    assert stats["contraste_dataset"]["impacto_estimado_usd"] == 25000
    vector = stats["contraste_dataset"]["comparativo_vectores"][0]
    assert vector["tipo_amenaza"] == "Phishing"
    assert vector["porcentaje_reportes_locales"] == 100
    assert vector["participacion_historica_pct"] == 100
    dashboard = client.get("/dashboard", headers=HTML)
    assert dashboard.status_code == 200
    assert "Chart" in dashboard.text and "datasetChart" in dashboard.text


def test_manejo_de_errores_html_json_y_validacion():
    assert client.delete("/comunidad/casos/999", headers=JSON).status_code == 404
    html_error = client.get("/informacion/inexistente", headers=HTML)
    assert html_error.status_code == 404
    assert "Error 404" in html_error.text
    invalid = client.post("/comunidad/casos", json={"usuario": "x", "titulo": "a", "experiencia": "c"})
    assert invalid.status_code == 422
    assert "detail" in invalid.json()
    invalid_severity = client.post(
        "/comunidad/casos",
        json={"usuario": "Analista", "titulo": "Reporte inválido", "experiencia": "Relato suficientemente extenso.", "severidad": "Crítica"},
    )
    assert invalid_severity.status_code == 422


def test_ia_terminal_html_y_static_resources():
    page = client.get("/ia", headers=HTML)
    assert page.status_code == 200
    assert "threat-analyzer.sh" in page.text
    css = client.get("/static/css/style.css")
    assert css.status_code == 200
    assert "#060913" in css.text
    poster = client.get("/static/media/video-poster.svg")
    assert poster.status_code == 200


def test_inicializacion_seed_database(monkeypatch):
    import app.database as database

    isolated_engine = create_engine("sqlite://", poolclass=StaticPool)
    isolated_sessions = sessionmaker(bind=isolated_engine, autoflush=False, expire_on_commit=False)
    monkeypatch.setattr(database, "engine", isolated_engine)
    monkeypatch.setattr(database, "SessionLocal", isolated_sessions)
    database.seed_database()
    with isolated_sessions() as db:
        assert db.scalar(select(func.count()).select_from(CasoUsuarioDB)) > 0
        assert db.scalar(select(func.count()).select_from(SolucionDB)) > 0
        assert db.scalar(select(func.count()).select_from(InfoItemDB)) > 0
        assert db.scalar(select(func.count()).select_from(DatasetAmenazaDB)) > 0
