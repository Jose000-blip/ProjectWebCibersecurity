# Proyecto Web de Ciberseguridad (MVP)

Este proyecto es una API interactiva desarrollada con **FastAPI** diseñada para informar y educar sobre ciberseguridad. Funciona como un foro y base de conocimiento donde los usuarios pueden aprender sobre amenazas, registrar incidentes que hayan sufrido, y recibir recomendaciones automatizadas.

## Características Principales

* **Módulo Informativo:** Endpoints para consultar tipos de ataques, métodos de defensa, herramientas y normativas/auditorías.
* **Participación Ciudadana (Comunidad):** Permite a los usuarios publicar casos de estafas o ciberataques que hayan experimentado y a la comunidad aportar soluciones.
* **Simulación de IA (RAG):** Un motor simulado que analiza el texto del incidente reportado por un usuario, lo etiqueta automáticamente (ej. Phishing, Ransomware) y ofrece una recomendación basada en fuentes externas.
* **Persistencia en CSV:** Cumpliendo con los requerimientos del MVP, el proyecto utiliza modelos puros de **Pydantic** y persiste toda la información leyendo y escribiendo en archivos `.csv`.

## Tecnologías y Requerimientos

* Python 3.8+
* FastAPI (Framework backend)
* Uvicorn (Servidor ASGI)
* Pydantic (Validación de datos)
* Pytest (Pruebas unitarias)

## Instalación y Uso

1. **Clonar el repositorio:**
   ```bash
   git clone [https://github.com/Jose000-blip/ProjectWebCibersecurity.git](https://github.com/Jose000-blip/ProjectWebCibersecurity.git)
   cd ProjectWebCibersecurity

2. **Instalar dependencias**
   pip install -r requirements.txt
   
3. **Ejecutar el servidor local**
   uvicorn app.main:app --reload

## Pruebas Unitarias
El proyecto incluye pruebas automatizadas para garantizar su correcto funcionamiento. Para ejecutarlas, simplemente corre el siguiente comando en la terminal:
* pytest
