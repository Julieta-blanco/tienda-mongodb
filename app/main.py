from fastapi import FastAPI, HTTPException, Path
from repositorios.producto_repo import ProductoRepository
from repositorios.pedido_repo import PedidoRepository
from esquemas.producto_esq import ProductoInput, ProductoUpdate, CategoriasValidas
from typing import Optional
from bson import json_util
import json
from datetime import datetime, timezone

app = FastAPI(title="API Tienda NoSQL")

# Repositorios
producto_repo = ProductoRepository()
pedido_repo = PedidoRepository()


# ----------- PRODUCTOS ------------

@app.get("/productos")
def listar_productos(
    categoria: Optional[CategoriasValidas] = None,
    marca: Optional[str] = None,
    etiqueta: Optional[str] = None,
    precio_max: Optional[int] = None,
    limite: int = 20
):
    productos = producto_repo.obtener_todos(categoria, marca, etiqueta, precio_max, limite)
    return json.loads(json_util.dumps(productos))


@app.get("/productos/{sku}")
def obtener_producto(sku: str = Path(..., description="Código único del producto (Ej: NOT-0001)")):
    producto = producto_repo.obtener_por_sku(sku)
    if not producto:
        raise HTTPException(status_code=404, detail="Producto no encontrado")
    return json.loads(json_util.dumps(producto))


@app.post("/productos", status_code=201)
def crear_producto(producto: ProductoInput):
    
    producto_data = producto.model_dump(exclude_none=True) # exclude_none=True evita guardar campos opcionales no enviados como null
    producto_data["activo"] = True
    producto_data["fecha_alta"] = datetime.now(timezone.utc)
    
    if producto_repo.obtener_por_sku(producto_data["sku"]):
        raise HTTPException(status_code=409, detail="El SKU ya existe en la base de datos")
    
    producto_id = producto_repo.crear(producto_data)
    return {"mensaje": "Producto creado exitosamente", "id": producto_id}


@app.delete("/productos/{sku}")
def borrar_producto(sku: str = Path(..., description="SKU del producto a dar de baja")):
    exito = producto_repo.baja_logica(sku)
    if not exito:
        raise HTTPException(status_code=404, detail="Producto no encontrado")
    return {"mensaje": "Producto dado de baja exitosamente"}


@app.patch("/productos/{sku}")
def actualizar_producto(
    producto: ProductoUpdate,
    sku: str = Path(..., description="SKU del producto a modificar (Ej: NOT-0001)")
):
    
    datos_a_actualizar = producto.model_dump(exclude_unset=True, exclude_none=True) # exclude_unset=True y exclude_none=True toman solo los campos enviados con valor
    
    if not datos_a_actualizar:
        raise HTTPException(status_code=400, detail="No se enviaron campos para actualizar")
        
    exito = producto_repo.actualizar(sku, datos_a_actualizar)
    if not exito:
        raise HTTPException(status_code=404, detail="Producto no encontrado")
        
    return {"mensaje": "Producto actualizado exitosamente"}


# --------------------- PEDIDOS -----------------

@app.get("/pedidos")
def listar_pedidos(estado: Optional[str] = None, limite: int = 10):
    pedidos = pedido_repo.obtener_ultimos(estado=estado, limite=limite)
    return json.loads(json_util.dumps(pedidos))


@app.get("/pedidos/cliente/{email}")
def pedidos_por_cliente(email: str):
    pedidos = pedido_repo.obtener_por_cliente(email)
    if not pedidos:
        raise HTTPException(status_code=404, detail="No se encontraron pedidos para este email")
    return json.loads(json_util.dumps(pedidos))


@app.get("/pedidos/{numero_pedido}")
def obtener_pedido(numero_pedido: str = Path(..., description="Número único de pedido (Ej: PED-2026-000001)")):
    pedido = pedido_repo.obtener_por_numero(numero_pedido)
    if not pedido:
        raise HTTPException(status_code=404, detail="Pedido no encontrado")
    return json.loads(json_util.dumps(pedido))