import os
from pymongo import MongoClient
from bson.objectid import ObjectId
import random
from datetime import datetime, timedelta, timezone

MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017/")
MONGO_DB = os.getenv("MONGO_DB", "tienda_online")
client = MongoClient(MONGO_URI)
db = client[MONGO_DB]

def crear_indices(database):
    database.productos.create_index("sku", unique=True)
    database.productos.create_index([("categoria", 1), ("precio", 1)])
    database.productos.create_index("etiquetas")

    database.pedidos.create_index("numero_pedido", unique=True)
    database.pedidos.create_index([("cliente.email", 1), ("fecha", -1)])
    database.pedidos.create_index([("estado", 1), ("fecha", -1)])

if __name__ == "__main__":
    db.productos.drop()
    db.pedidos.drop()

    random.seed(42)


    FECHA_INAUGURACION = datetime(2026, 1, 1, 12, 0, tzinfo=timezone.utc)

    categorias_data = {
        "Notebooks": {"singular": "Notebook", "marcas": ["Lenovo", "Dell", "HP", "Apple"]},
        "Celulares": {"singular": "Celular", "marcas": ["Samsung", "Apple", "Motorola", "Xiaomi"]},
        "Accesorios": {"singular": "Accesorio", "marcas": ["Logitech", "Genius", "Razer", "Sony"]},
        "Indumentaria": {"singular": "Prenda", "marcas": ["Nike", "Adidas", "Zara", "Puma"]},
        "Libros": {"singular": "Libro", "marcas": ["Planeta", "Penguin", "Siglo XXI"]},
        "Hogar": {"singular": "Artículo", "marcas": ["Philips", "LG", "Atma", "Liliana"]}
    }

    productos_dict = {}

    for i in range(1, 61):
        categoria = random.choice(list(categorias_data.keys()))
        marca = random.choice(categorias_data[categoria]["marcas"])
        
        precio_base = random.randint(10000, 1500000)
        
        producto = {
            "_id": ObjectId(),
            "sku": f"{categoria[:3].upper()}-{str(i).zfill(4)}",
            "nombre": f"{categorias_data[categoria]['singular']} {marca} Modelo {i}",
            "categoria": categoria,
            "marca": marca,
            "precio": precio_base,
            "stock": random.randint(50, 200),
            "etiquetas": [categoria.lower(), "oferta" if random.random() > 0.8 else "novedad"],
            "activo": True,
            "fecha_alta": FECHA_INAUGURACION
        }

        if i % 2 == 0:
            producto["descripcion"] = f"{categorias_data[categoria]['singular']} {marca} para uso general"

        if categoria in ["Notebooks", "Celulares"]:
            producto["especificaciones"] = {
                "ram_gb": random.choice([4, 8, 16, 32]),
                "almacenamiento": random.choice(["128GB", "256GB", "512GB", "1TB"])
            }
            producto["proveedor"] = {"nombre": "TecnoDistribuidora SA", "pais": "Argentina"}
        elif categoria == "Indumentaria":
            producto["especificaciones"] = {
                "talles": ["S", "M", "L", "XL"],
                "color": random.choice(["Negro", "Blanco", "Azul"])
            }
        elif categoria == "Libros":
            producto["especificaciones"] = {
                "autor": f"Autor {i}",
                "paginas": random.randint(150, 800)
            }
        
        productos_dict[producto["sku"]] = producto

    # Casos Límite
    productos_dict["LIM-0001"] = {"_id": ObjectId(), "sku": "LIM-0001", "nombre": "Producto Sin Stock", "categoria": "Accesorios", "precio": 15000, "stock": 0, "activo": True, "fecha_alta": FECHA_INAUGURACION}
    productos_dict["LIM-0002"] = {"_id": ObjectId(), "sku": "LIM-0002", "nombre": "Producto Inactivo", "categoria": "Hogar", "precio": 20000, "stock": 10, "activo": False, "fecha_alta": FECHA_INAUGURACION}

    ubicaciones = [
        ("Córdoba", "Córdoba", "5000"),
        ("Rosario", "Santa Fe", "2000"),
        ("CABA", "Buenos Aires", "1000"),
        ("Mendoza", "Mendoza", "5500")
    ]

    perfiles_clientes = []
    for i in range(1, 41):
        ciudad, provincia, cp = ubicaciones[i % len(ubicaciones)]
        cliente = {
            "nombre": f"Nombre{i}",
            "apellido": f"Apellido{i}",
            "email": f"cliente{i}@example.com"
        }
        if i % 5 != 0:
            cliente["telefono"] = f"+54 351 {random.randint(1000000, 9999999)}"
        if i % 7 != 0:
            cliente["direccion"] = {"calle": "Av. Principal", "numero": i*10, "ciudad": ciudad, "provincia": provincia, "codigo_postal": cp}
        perfiles_clientes.append(cliente)

    pedidos = []
    skus_disponibles = list(productos_dict.keys())
    metodos_pago = ["tarjeta", "transferencia", "efectivo"]

    for i in range(1, 251):
        cliente = random.choice(perfiles_clientes)
        
        cant_items = random.randint(1, 4)
        skus_elegidos = random.sample(skus_disponibles, cant_items)
        
        items = []
        total_pedido = 0
        
        fecha_pedido = FECHA_INAUGURACION + timedelta(days=random.randint(1, 240), hours=random.randint(1, 12))
        
        for sku in skus_elegidos:
            prod = productos_dict[sku]
            cantidad = random.randint(1, 3)
            if i == 50: cantidad = 20
            
            if prod["stock"] >= cantidad and prod["activo"]:
                prod["stock"] -= cantidad
                precio_unit = prod["precio"]
                subtotal = precio_unit * cantidad
                total_pedido += subtotal
                
                items.append({
                    "producto_id": prod["_id"],
                    "sku": prod["sku"],
                    "nombre": prod["nombre"],
                    "precio_unitario": precio_unit,
                    "cantidad": cantidad,
                    "subtotal": subtotal
                })
                
        if not items:
            continue
            
        estado_final = random.choices(["pendiente", "pagado", "enviado", "entregado", "cancelado"], weights=[5, 10, 15, 60, 10])[0]
        
        historial = [{"estado": "pendiente", "fecha": fecha_pedido}]
        
        if estado_final == "cancelado":
            historial.append({"estado": "cancelado", "fecha": fecha_pedido + timedelta(hours=2)})
            for item in items:
                productos_dict[item["sku"]]["stock"] += item["cantidad"]
        else:
            if estado_final in ["pagado", "enviado", "entregado"]:
                historial.append({"estado": "pagado", "fecha": fecha_pedido + timedelta(hours=1)})
            if estado_final in ["enviado", "entregado"]:
                historial.append({"estado": "enviado", "fecha": fecha_pedido + timedelta(days=1)})
            if estado_final == "entregado":
                historial.append({"estado": "entregado", "fecha": fecha_pedido + timedelta(days=3)})

        pedido = {
            "cliente": cliente,
            "fecha": fecha_pedido,
            "estado": estado_final,
            "items": items,
            "total": total_pedido,
            "metodo_pago": metodos_pago[i % len(metodos_pago)],
            "historial_estados": historial
        }
        if "direccion" in cliente and estado_final != "cancelado":
            pedido["envio"] = {"costo": 6500, "fecha_estimada": fecha_pedido + timedelta(days=4)}
            
        pedidos.append(pedido)

    
    pedidos.sort(key=lambda p: p["fecha"]) # Se ordena cronológicamente para que el número de pedido sea correlativo con la fecha
    for idx, p in enumerate(pedidos, 1):
        p["numero_pedido"] = f"PED-2026-{str(idx).zfill(6)}"

    db.productos.insert_many(productos_dict.values())
    db.pedidos.insert_many(pedidos)

    crear_indices(db)

    # Verificación de cantidad y consistencia básica --> 5.2
    ids_productos = set(db.productos.distinct("_id"))
    assert db.productos.count_documents({"stock": {"$lt": 0}}) == 0, "Error: Hay productos con stock negativo"
    for ped in db.pedidos.find():
        assert ped["total"] == sum(i["subtotal"] for i in ped["items"]), "Error: El total no coincide con la suma de subtotales"
        assert all(i["producto_id"] in ids_productos for i in ped["items"]), "Error: Referencia a producto inexistente"

    print("--- CARGA FINALIZADA CON ÉXITO ---")
    print(f"Productos insertados: {db.productos.count_documents({})}")
    print(f"Pedidos insertados: {db.pedidos.count_documents({})}")
    print("Verificación de consistencia básica aprobada (stock >= 0, totales e IDs válidos).")