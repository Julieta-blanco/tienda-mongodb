# Tienda Online — Backend Analítico y Base de Datos NoSQL (MongoDB)

Backend de comercio electrónico, modelado documental en **MongoDB**, API REST con **FastAPI** (patrón Repositorio), evaluación de rendimiento con índices, análisis de datos en **Python (Pandas / Matplotlib)** y despliegue reproducible con **Docker Compose**.

## Modelo documental y decisiones de diseño

El catálogo incluye productos heterogéneos (Notebooks, Celulares, Accesorios, Indumentaria, Libros y Hogar), por lo que se optó por un modelo documental en MongoDB (`tienda_online`) con dos colecciones principales:

- **`productos` (62 documentos):** atributos obligatorios comunes (`sku`, `nombre`, `categoria`, `precio`, `stock`, `activo`, `fecha_alta`) y subdocumentos flexibles según rubro (`especificaciones`, `proveedor`, `etiquetas`). Implementa baja lógica mediante `activo: false` para preservar la integridad de pedidos históricos.
- **`pedidos` (250 documentos):** documentos autocontenidos que embeben el detalle de `items` (con copia de `sku`, `nombre` y `precio_unitario` al momento de la compra), el subdocumento `cliente` y el arreglo `historial_estados`.

## API REST (FastAPI)

Construida con arquitectura en capas (`main.py` → `repositorios/` → `esquemas/` con validación Pydantic):

- **Productos:** `GET /productos` (filtros por categoría, marca, etiqueta y precio máximo), `GET /productos/{sku}`, `POST /productos`, `PATCH /productos/{sku}` y `DELETE /productos/{sku}` (baja lógica).
- **Pedidos:** `GET /pedidos`, `GET /pedidos/{numero_pedido}` y `GET /pedidos/cliente/{email}`.
- Documentación interactiva disponible en `http://localhost:8000/docs` (Swagger UI).

## Índices y análisis de rendimiento

Se definieron 6 índices (2 únicos y 4 de rendimiento) y se validaron con `.explain("executionStats")` en `scripts/analisis_indices.py`:

| Caso de prueba | Sin índice | Con índice | Documentos examinados |
| :--- | :--- | :--- | :--- |
| `categoria: "Notebooks"` y `precio > 500000` | `COLLSCAN` | `IXSCAN` (`categoria_1_precio_1`) | 62 → 9 |
| `cliente.email` ordenado por `fecha: -1` | `COLLSCAN` | `IXSCAN` (`cliente.email_1_fecha_-1`) | 250 → 4 (-98,4 %) |
| Solo `precio > 500000` (regla del prefijo) | `COLLSCAN` | `COLLSCAN` | 62 → 62 |

## Análisis de datos y hallazgos

El script `analisis/analisis_datos.py` extrae los documentos con PyMongo, aplana los ítems embebidos y cruza el catálogo para generar métricas de negocio:

- **Facturación y ticket:** sobre 250 pedidos (222 efectivos y 28 cancelados), se registraron **$909.555.664 ARS** en ventas, con un ticket promedio de **$4.097.098 ARS** (mediana: $3.830.182 ARS).
- **Liderazgo por categoría:** **Notebooks** (28,1 %) y **Hogar** (20,9 %) concentran el 49 % de los ingresos totales.
- **Desbalance de inventario:** **Celulares** acumula el mayor stock físico (1.459 unidades; $1.217,2M inmovilizados), pero aporta solo el 15,6 % de la facturación.

### Visualizaciones

![Evolución mensual de facturación](analisis/grafico_1_evolucion_mensual.png)

![Comparativa por categoría: facturación vs. stock](analisis/grafico_2_categorias_ventas_stock.png)

![Top 8 productos con mayor rotación](analisis/grafico_3_top_rotacion.png)

## Estructura del repositorio

    tienda-mongodb/
    ├── docker-compose.yml       # Servicios mongo (con volumen y healthcheck) y api
    ├── .env.example             # Variables de entorno de ejemplo
    ├── README.md
    ├── app/
    │   ├── Dockerfile
    │   ├── requirements.txt
    │   ├── main.py              # Endpoints FastAPI
    │   ├── repositorios/        # Acceso a datos con PyMongo
    │   └── esquemas/            # Validaciones Pydantic
    ├── scripts/
    │   ├── carga_datos.py       # Generador reproducible (seed=42) e índices
    │   ├── consultas.py         # 10 consultas y pipelines de agregación
    │   └── analisis_indices.py  # Comparativa de ejecución con explain()
    └── analisis/
        ├── analisis_datos.py    # Análisis con Pandas y Matplotlib
        ├── grafico_1_evolucion_mensual.png
        ├── grafico_2_categorias_ventas_stock.png
        └── grafico_3_top_rotacion.png

## Cómo ejecutar el proyecto

1. Crear el archivo `.env` a partir de `.env.example` (copiar y renombrar).
2. Levantar los contenedores de MongoDB y la API:

    docker compose up -d --build

3. Poblar la base de datos e inicializar los índices:

    python scripts/carga_datos.py

4. Ejecutar consultas, análisis de índices y gráficos:

    python scripts/consultas.py
    python scripts/analisis_indices.py
    python analisis/analisis_datos.py

5. Detener el entorno conservando los datos:

    docker compose down

---

*Proyecto académico desarrollado en equipo para la materia Base de Datos Aplicada (Ingeniería en Informática).*