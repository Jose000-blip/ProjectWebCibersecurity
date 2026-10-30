from fastapi.testclient import TestClient
from app.main import app
import os
import pytest

client = TestClient(app)


# ==========================================
# CONFIGURACIÓN (Fixture)
# ==========================================

@pytest.fixture(autouse=True)
def limpiar_archivos_csv():
    """
    Se ejecuta automáticamente antes de cada prueba para garantizar un entorno limpio.
    """
    archivos_prueba = ["informacion.csv", "casos.csv", "soluciones.csv"]
    for archivo in archivos_prueba:
        if os.path.exists(archivo):
            os.remove(archivo)
    yield


# ==========================================
# 1. PRUEBA DE ESTADO
# ==========================================

def test_1_raiz_estado_sistema():
    """Verifica que el servidor inicie correctamente y detecte la persistencia CSV."""
    response = client.get("/")
    assert response.status_code == 200
    assert response.json()["sistema"] == "Operativo"
    assert "CSV" in response.json()["persistencia"]


# ==========================================
# PRUEBAS: MÓDULO INFORMATIVO
# ==========================================

def test_2_crear_informacion_exitosa():
    """Prueba la inserción de un nuevo artículo informativo."""
    payload = {"titulo": "DDoS", "descripcion": "Denegación de servicio", "categoria": "ataques"}
    response = client.post("/informacion/", json=payload)
    assert response.status_code == 200
    assert response.json()["titulo"] == "DDoS"
    assert response.json()["id"] == 1


def test_3_leer_informacion_por_categoria_existente():
    """Verifica que el filtrado por categoría devuelva solo los elementos correctos."""
    client.post("/informacion/", json={"titulo": "Nmap", "descripcion": "Escáner", "categoria": "herramientas"})
    client.post("/informacion/", json={"titulo": "Phishing", "descripcion": "Engaño", "categoria": "ataques"})

    response = client.get("/informacion/herramientas")
    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["titulo"] == "Nmap"


def test_4_leer_informacion_categoria_inexistente():
    """Valida el manejo de errores (404) al buscar categorías vacías."""
    response = client.get("/informacion/auditorias")
    assert response.status_code == 404
    assert response.json()["detail"] == "Categoría sin datos o no encontrada."


# ==========================================
# PRUEBAS: COMUNIDAD Y RAG (IA)
# ==========================================

def test_5_publicar_caso_phishing_ia():
    """Verifica que la IA asigne la etiqueta 'Phishing' si detecta la palabra 'correo'."""
    payload = {"usuario": "UserA", "titulo": "Ataque", "experiencia": "Un correo raro me llegó."}
    response = client.post("/comunidad/casos", json=payload)
    assert response.status_code == 200
    assert "Phishing" in response.json()["etiquetas_ia"]


def test_6_publicar_caso_fraude_financiero_ia():
    """Verifica que la IA asigne la etiqueta 'Fraude Financiero' al detectar 'tarjeta'."""
    payload = {"usuario": "UserB", "titulo": "Robo", "experiencia": "Clonaron mi tarjeta de crédito."}
    response = client.post("/comunidad/casos", json=payload)
    assert response.status_code == 200
    assert "Fraude Financiero" in response.json()["etiquetas_ia"]


def test_7_publicar_caso_amenaza_generica_ia():
    """Verifica el comportamiento por defecto si no hay palabras clave."""
    payload = {"usuario": "UserC", "titulo": "Duda", "experiencia": "Mi PC está muy lenta hoy."}
    response = client.post("/comunidad/casos", json=payload)
    assert response.status_code == 200
    assert response.json()["etiquetas_ia"] == "Amenaza Genérica"


def test_8_buscar_casos_por_palabra_clave():
    """Prueba el filtro de búsqueda integrado en el listado de casos."""
    client.post("/comunidad/casos", json={"usuario": "U1", "titulo": "Virus", "experiencia": "Descargué un troyano."})
    client.post("/comunidad/casos", json={"usuario": "U2", "titulo": "Robo", "experiencia": "Me robaron el celular."})

    response = client.get("/comunidad/casos?palabra_clave=troyano")
    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["usuario"] == "U1"


def test_9_paginacion_de_casos():
    """Prueba que los parámetros skip y limit devuelvan la cantidad correcta de datos."""
    for i in range(5):
        client.post("/comunidad/casos", json={"usuario": f"U{i}", "titulo": f"T{i}", "experiencia": f"Exp {i}"})

    # Pedir 2 registros saltando los 2 primeros (debe devolver el índice 2 y 3)
    response = client.get("/comunidad/casos?skip=2&limit=2")
    assert response.status_code == 200
    datos = response.json()
    assert len(datos) == 2
    assert datos[0]["usuario"] == "U2"
    assert datos[1]["usuario"] == "U3"


def test_10_eliminar_caso_existente():
    """Verifica la eliminación correcta (DELETE) de un caso mediante Borrado Lógico."""
    post_req = client.post("/comunidad/casos", json={"usuario": "U1", "titulo": "Test", "experiencia": "Test"})
    caso_id = post_req.json()["id"]

    del_req = client.delete(f"/comunidad/casos/{caso_id}")
    assert del_req.status_code == 200
    # Verifica que el mensaje coincida con la actualización del borrado lógico
    assert "desactivado" in del_req.json()["mensaje"]

    # Comprobar que ya no aparece en el GET listado (ya que lista solo activos)
    get_req = client.get("/comunidad/casos")
    assert len(get_req.json()) == 0


def test_11_eliminar_caso_inexistente():
    """Valida el error 404 al intentar borrar un ID que no existe."""
    del_req = client.delete("/comunidad/casos/999")
    assert del_req.status_code == 404


# ==========================================
# PRUEBAS: SOLUCIONES Y VOTOS
# ==========================================

def test_12_aportar_y_votar_solucion():
    """Prueba el flujo completo: crear caso, agregar solución y votar (PATCH)."""
    # 1. Crear caso
    caso = client.post("/comunidad/casos", json={"usuario": "U1", "titulo": "T1", "experiencia": "E1"}).json()

    # 2. Agregar solución
    payload_sol = {"id_caso": caso["id"], "usuario": "Experto", "consejo_o_solucion": "Haz esto"}
    solucion = client.post("/comunidad/soluciones", json=payload_sol).json()
    assert solucion["votos_utiles"] == 0

    # 3. Votar la solución
    voto_req = client.patch(f"/comunidad/soluciones/{solucion['id']}/votar")
    assert voto_req.status_code == 200
    assert voto_req.json()["solucion"]["votos_utiles"] == 1


# ==========================================
# PRUEBAS: ESTADÍSTICAS
# ==========================================

def test_13_panel_estadisticas():
    """Verifica que el endpoint de estadísticas lea y cuente todos los CSV correctamente."""
    client.post("/informacion/", json={"titulo": "I1", "descripcion": "D1", "categoria": "ataques"})
    caso = client.post("/comunidad/casos", json={"usuario": "U1", "titulo": "C1", "experiencia": "correo raro"}).json()
    client.post("/comunidad/soluciones", json={"id_caso": caso["id"], "usuario": "Exp", "consejo_o_solucion": "S1"})

    response = client.get("/estadisticas/")
    assert response.status_code == 200
    datos = response.json()
    assert datos["resumen_general"]["total_casos_reportados"] == 1
    assert datos["resumen_general"]["total_soluciones_comunidad"] == 1
    assert datos["resumen_general"]["articulos_informativos"] == 1
    assert "Phishing" in datos["top_amenazas_detectadas"]