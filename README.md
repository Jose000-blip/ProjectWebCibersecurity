# Plataforma Web Interactiva de Ciberseguridad

Aplicación educativa para reportar incidentes, compartir mitigaciones, consultar una base de conocimiento y explorar indicadores agregados. La persistencia relacional usa SQLAlchemy; los navegadores reciben plantillas Jinja2 y los clientes API reciben JSON según `Accept`.

> El clasificador es determinista y orientativo, no un modelo de IA ni un servicio de respuesta a incidentes. Las cantidades iniciales del dataset son demostrativas (no estadísticas oficiales) y sus fuentes indican únicamente la taxonomía de referencia; para análisis operativo deben reemplazarse por datasets descargados y verificados.

## Arquitectura

- **FastAPI**: API documentada en `/docs`, rutas web y negociación de representación HTML/JSON.
- **SQLAlchemy 2**: `CasoUsuario`, `Solucion`, `InfoItem` y `DatasetAmenaza`; SQLite local y PostgreSQL mediante `DATABASE_URL`.
- **Pydantic V2**: validación de entradas y serialización de respuestas.
- **Jinja2 / StaticFiles**: vistas accesibles y recursos bajo `/static`.
- **Reglas de negocio**: casos y soluciones se desactivan (soft delete); artículos informativos se eliminan físicamente. El histórico local queda consultable con `?historico=true`.
- **Contraste estadístico**: compara la proporción de reportes locales por vector con la participación del vector en el último registro disponible del dataset y estima impacto usando costos promedio. No representa pérdidas observadas.
- **Interfaz SOC/Cyber-Forense**: telemetría de estado, expedientes identificados, consola de triage, tablas de correlación y dashboard Bento responsivo.

## Ejecución local

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Sin `DATABASE_URL` se crea `sqlite:///./ciberseguridad.db`. `seed_database()` crea las tablas y solo inicializa categorías que estén vacías. Para PostgreSQL:

```powershell
$env:DATABASE_URL = "postgresql://usuario:clave@host:5432/ciberseguridad"
uvicorn app.main:app --reload
```

Ejecuta las pruebas con `python -m pytest`. Evidencias se guardan en `app/static/uploads/`; el almacenamiento local de archivos no es persistente en muchos planes de contenedores, por lo que un despliegue real debe usar almacenamiento de objetos durable.

## Endpoints

Las rutas de API aceptan `Accept: application/json` (JSON). Con `Accept: text/html`, las páginas renderizan Jinja y los formularios POST exitosos redirigen con HTTP 303.

| Método | Ruta | Uso |
|---|---|---|
| GET | `/` | Inicio HTML o estado JSON |
| GET | `/comunidad` | Vista de comunidad |
| GET, POST | `/comunidad/casos` | Listar/buscar y crear casos; admite evidencia en multipart |
| GET | `/comunidad/casos/{id}` | Detalle HTML o caso JSON |
| DELETE | `/comunidad/casos/{id}` | Desactivar caso |
| GET | `/comunidad/casos/{id}/soluciones` | Soluciones activas |
| POST | `/comunidad/soluciones` | Crear solución |
| PATCH | `/comunidad/soluciones/{id}/votar` | Registrar voto útil |
| DELETE | `/comunidad/soluciones/{id}` | Desactivar solución |
| GET, POST | `/informacion/` | Consultar base de conocimiento / crear artículo |
| GET | `/informacion/{ataques\|defensas\|herramientas}` | Filtrar por categoría |
| DELETE | `/informacion/{id}` | Eliminar artículo físicamente |
| GET | `/ia` | Analizador HTML |
| POST | `/ia/analizar-incidente` | Clasificación y recomendaciones MITRE/NIST |
| GET | `/estadisticas/`, `/dashboard` | Métricas JSON o dashboard HTML con gráficas |
| GET | `/buscar?q=...` | Búsqueda global en casos activos, soluciones activas y artículos |
| GET | `/docs` | Swagger UI / OpenAPI |

El listado de casos admite `palabra_clave`, `categoria`, `estado`, `historico`, `skip` y `limit`. Las cargas de imágenes admiten JPEG, PNG, GIF o WebP hasta 5 MiB; el servidor valida extensión, MIME, firma y tamaño. El analizador orientativo devuelve severidad, pasos de mitigación, mapeo MITRE ATT&CK y prácticas NIST CSF 2.0.

## Despliegue

- **Render**: Blueprint `render.yaml` crea un servicio web y PostgreSQL; configura secretos adicionales desde el panel.
- **Railway / Koyeb**: instala `requirements.txt`, configura `DATABASE_URL` y usa `uvicorn app.main:app --host 0.0.0.0 --port $PORT`.
- **Docker**: `docker build -t cybercomunidad .` y ejecuta con `DATABASE_URL` y `PORT` configurados.
- Para producción, servir evidencias con almacenamiento duradero; HTTPS, autenticación/autorización, límites de tasa y revisión de contenido deben añadirse antes de exponer funciones de escritura públicamente.

## Diagramas

### 1. Clases
```mermaid
classDiagram
  class CasoUsuario {
    +int id
    +str usuario
    +str titulo
    +str experiencia
    +str etiquetas_ia
    +str severidad
    +str estado
    +datetime fecha_creacion
  }
  class Solucion {
    +int id
    +int id_caso
    +str usuario
    +str consejo_o_solucion
    +int votos_utiles
    +str estado
  }
  class InfoItem {
    +int id
    +str titulo
    +str descripcion
    +str categoria
  }
  class DatasetAmenaza {
    +int id
    +int anio
    +str tipo_amenaza
    +str sector_afectado
    +int incidentes_reportados
    +float costo_promedio_usd
  }
  CasoUsuario "1" --> "0..*" Solucion : propone
```

### 2. Entidad-relación
```mermaid
erDiagram
  CASOS ||--o{ SOLUCIONES : tiene
  CASOS {
    int id PK
    string usuario
    string titulo
    text experiencia
    string etiquetas_ia
    string severidad
    string imagen_evidencia
    string estado
    datetime fecha_creacion
  }
  SOLUCIONES {
    int id PK
    int id_caso FK
    string usuario
    text consejo_o_solucion
    int votos_utiles
    string estado
    datetime fecha_creacion
  }
  INFO_ITEMS {
    int id PK
    string titulo
    text descripcion
    string categoria
    string imagen_url
    string video_url
  }
  DATASET_AMENAZAS {
    int id PK
    int anio
    string tipo_amenaza
    string sector_afectado
    int incidentes_reportados
    float costo_promedio_usd
    string fuente
  }
```

### 3. Actividades: reporte, clasificación y baja lógica
```mermaid
flowchart TD
  A[Usuario reporta incidente] --> B{Validación Pydantic y archivo}
  B -- inválido --> C[Error 422]
  B -- válido --> D[Clasificador por patrones]
  D --> E[Guardar caso Activo en SQL]
  E --> F[Comparar categoría con dataset]
  F --> G[Publicar caso y mostrar métricas]
  G --> H{Solicitud de desactivación}
  H --> I[estado = Inactivo]
  I --> J[Conservar registro para auditoría]
```

### 4. Despliegue
```mermaid
flowchart LR
  U[Navegador / cliente API] -->|HTTPS| W[Render / contenedor FastAPI]
  W --> T[Jinja2 y recursos estáticos]
  W --> ORM[SQLAlchemy]
  ORM --> DB[(PostgreSQL administrado)]
  W --> FS[Uploads locales o almacenamiento de objetos]
  W -. fallback desarrollo .-> SQLITE[(SQLite local)]
```

### 5. Mapa de endpoints
```mermaid
flowchart TD
  Home["/"] --> Community["/comunidad"]
  Community --> Cases["/comunidad/casos"]
  Cases --> Detail["/comunidad/casos/{id}"]
  Detail --> Solutions["/comunidad/soluciones"]
  Home --> Knowledge["/informacion/"]
  Home --> IA["/ia/analizar-incidente"]
  Home --> Dashboard["/estadisticas/"]
  Home --> Search["/buscar?q=..."]
  Home --> Docs["/docs"]
```
