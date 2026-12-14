import os
from pymongo import MongoClient
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.ticker as ticker


MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017/")
MONGO_DB = os.getenv("MONGO_DB", "tienda_online")
client = MongoClient(MONGO_URI)
db = client[MONGO_DB]

# directorio de salida para las imágenes
OUTPUT_DIR = os.path.dirname(os.path.abspath(__file__))

productos_raw = list(db.productos.find())
pedidos_raw = list(db.pedidos.find())

if not productos_raw or not pedidos_raw:
    raise RuntimeError("La base de datos está vacía. Ejecute primero scripts/carga_datos.py")

# PREPARACIÓN DE DATOS CON PANDAS
df_productos = pd.DataFrame(productos_raw)
df_pedidos = pd.DataFrame(pedidos_raw)

# se convierte la fecha a datetime y extrae el período mensual (Año-Mes)
df_pedidos["fecha"] = pd.to_datetime(df_pedidos["fecha"])
df_pedidos["mes"] = df_pedidos["fecha"].dt.strftime("%Y-%m")

# pedidos válidos 
df_pedidos_validos = df_pedidos[df_pedidos["estado"] != "cancelado"].copy()

# Se desanida el arreglo de items de los pedidos válidos para analizar rotación
items_list = []
for _, pedido in df_pedidos_validos.iterrows():
    for item in pedido["items"]:
        items_list.append({
            "numero_pedido": pedido["numero_pedido"],
            "mes": pedido["mes"],
            "sku": item["sku"],
            "nombre": item["nombre"],
            "cantidad": item["cantidad"],
            "precio_unitario": item["precio_unitario"],
            "subtotal": item["subtotal"]
        })
df_items = pd.DataFrame(items_list)

# Se cruzan los ítems vendidos con la categoría del producto
df_items = df_items.merge(
    df_productos[["sku", "categoria"]],
    on="sku",
    how="left"
)

# ---------------- CÁLCULO DE INDICADORES Y MÉTRICAS DEL DOMINIO -------------------
print("-----------------                       -----------------")
print("        INDICADORES DE NEGOCIO (TIENDA ONLINE)         ")
print("-----------------                       -----------------")

# Indicador 1: Resumen general de ventas y Ticket Promedio
facturacion_total = df_pedidos_validos["total"].sum()
ticket_promedio = df_pedidos_validos["total"].mean()
mediana_ticket = df_pedidos_validos["total"].median()
total_pedidos_validos = len(df_pedidos_validos)
tasa_cancelacion = (len(df_pedidos[df_pedidos["estado"] == "cancelado"]) / len(df_pedidos)) * 100

print(f"\n[1] MÉTRICAS FINANCIERAS (de pedidos):    ")
print(f"  - Pedidos efectivos       : {total_pedidos_validos} de {len(df_pedidos)} ({tasa_cancelacion:.1f}% cancelados)")
print(f"  - Facturación total       : ${facturacion_total:,.0f} ARS")
print(f"  - Ticket promedio         : ${ticket_promedio:,.0f} ARS")
print(f"  - Mediana de ticket       : ${mediana_ticket:,.0f} ARS")

# Indicador 2: Stock y precio promedio por categoría (solo productos activos)
df_prod_activos = df_productos[df_productos["activo"] == True].copy()
df_prod_activos["valor_inventario"] = df_prod_activos["precio"] * df_prod_activos["stock"]

resumen_categorias = df_prod_activos.groupby("categoria").agg(
    cantidad_skus=("sku", "count"),
    stock_total=("stock", "sum"),
    precio_promedio=("precio", "mean"),
    valor_inventario=("valor_inventario", "sum")
).sort_values(by="valor_inventario", ascending=False)

print("\n[2] PRODUCTOS EN EL INVENTARIO:     ")
print(resumen_categorias.to_string(formatters={
    "precio_promedio": "${:,.0f}".format,
    "valor_inventario": "${:,.0f}".format
}))

# Indicador 3: Facturación y unidades vendidas por categoría
ventas_categoria = df_items.groupby("categoria").agg(
    unidades_vendidas=("cantidad", "sum"),
    ingresos_totales=("subtotal", "sum")
).sort_values(by="ingresos_totales", ascending=False)
ventas_categoria["participacion_%"] = (ventas_categoria["ingresos_totales"] / facturacion_total) * 100

print("\n[3] RENDIMIENTO DE VENTAS POR CATEGORÍA:      ")
print(ventas_categoria.to_string(formatters={
    "ingresos_totales": "${:,.0f}".format,
    "participacion_%": "{:.1f}%".format
}))

# Indicador 4: Distribución de pedidos por estado
pedidos_por_estado = df_pedidos["estado"].value_counts().reset_index()
pedidos_por_estado.columns = ["estado", "cantidad"]
pedidos_por_estado["porcentaje"] = (pedidos_por_estado["cantidad"] / len(df_pedidos)) * 100

print("\n[4]  ESTADO DE LOS PEDIDOS:        ")
print(pedidos_por_estado.to_string(index=False, formatters={"porcentaje": "{:.1f}%".format}))

# Indicador 5: Evolución mensual de facturación y ticket promedio
evolucion_mensual = df_pedidos_validos.groupby("mes").agg(
    pedidos=("numero_pedido", "count"),
    facturacion=("total", "sum"),
    ticket_promedio=("total", "mean")
).sort_index()

print("\n[5] EVOLUCIÓN MENSUAL DE VENTAS:        ")
print(evolucion_mensual.to_string(formatters={
    "facturacion": "${:,.0f}".format,
    "ticket_promedio": "${:,.0f}".format
}))



# ------------------------------------------------- GRAFICOS -----------------------------------------------------------
plt.style.use("seaborn-v0_8-whitegrid" if "seaborn-v0_8-whitegrid" in plt.style.available else "default")
formato_millones = ticker.FuncFormatter(lambda x, pos: f"${x/1e6:.1f}M")


# --- GRÁFICO 1: Evolución mensual de facturación (Líneas) ---
fig, ax = plt.subplots(figsize=(9, 5))
ax.plot(
    evolucion_mensual.index,
    evolucion_mensual["facturacion"],
    marker="o",
    linewidth=2.5,
    color="#1f77b4"
)
ax.set_title("Evolución Mensual de Facturación (2026)", fontsize=13, fontweight="bold", pad=12)
ax.set_xlabel("Período (Año-Mes)", fontsize=11)
ax.set_ylabel("Facturación (Millones de ARS)", fontsize=11)
ax.yaxis.set_major_formatter(formato_millones)
ax.grid(True, linestyle="--", alpha=0.6)

for mes, valor in zip(evolucion_mensual.index, evolucion_mensual["facturacion"]):
    ax.annotate(
        f"${valor/1e6:.1f}M",
        (mes, valor),
        textcoords="offset points",
        xytext=(0, 8),
        ha="center",
        fontsize=9,
        fontweight="bold"
    )

plt.tight_layout()
ruta_g1 = os.path.join(OUTPUT_DIR, "grafico_1_evolucion_mensual.png")
plt.savefig(ruta_g1, dpi=150)
plt.close()


# --- GRÁFICO 2: Ingresos vs. Stock disponible por Categoría (Barras comparativas) ---
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 5))

# GA: Ingresos por categoría
categorias_orden = ventas_categoria.index
ax1.barh(categorias_orden, ventas_categoria["ingresos_totales"], color="#2ca02c")
ax1.invert_yaxis()
ax1.set_title("Ingresos Totales por Categoría", fontsize=12, fontweight="bold")
ax1.set_xlabel("Ingresos (Millones de ARS)")
ax1.xaxis.set_major_formatter(formato_millones)

# GB: Stock disponible por categoría
stock_reordenado = resumen_categorias.loc[categorias_orden, "stock_total"]
ax2.barh(categorias_orden, stock_reordenado, color="#ff7f0e")
ax2.invert_yaxis()
ax2.set_title("Stock Actual Disponible (Unidades)", fontsize=12, fontweight="bold")
ax2.set_xlabel("Unidades en Stock")

plt.suptitle("Comparativa por Categoría: Facturación vs. Nivel de Stock", fontsize=14, fontweight="bold")
plt.tight_layout()
ruta_g2 = os.path.join(OUTPUT_DIR, "grafico_2_categorias_ventas_stock.png")
plt.savefig(ruta_g2, dpi=150)
plt.close()


# --- GRÁFICO 3: Top 8 Productos con Mayor Rotación (Barras Horizontales) ---
top_productos = (
    df_items.groupby(["sku", "nombre"])["cantidad"]
    .sum()
    .reset_index()
    .sort_values(by="cantidad", ascending=False)
    .head(8)
)
top_productos["etiqueta"] = top_productos["sku"] + " - " + top_productos["nombre"]

fig, ax = plt.subplots(figsize=(10, 5))
barras = ax.barh(top_productos["etiqueta"], top_productos["cantidad"], color="#9467bd")
ax.invert_yaxis()
ax.set_title("Top 8 Productos con Mayor Rotación (Unidades Vendidas)", fontsize=13, fontweight="bold", pad=12)
ax.set_xlabel("Unidades Vendidas", fontsize=11)

for barra in barras:
    ancho = barra.get_width()
    ax.text(ancho + 0.3, barra.get_y() + barra.get_height()/2, f"{int(ancho)} u.", va="center", fontsize=9)

plt.tight_layout()
ruta_g3 = os.path.join(OUTPUT_DIR, "grafico_3_top_rotacion.png")
plt.savefig(ruta_g3, dpi=150)
plt.close()

print("\n=================================================================")
print("Gráficos exportados exitosamente en:")
print(f"  1) {ruta_g1}")
print(f"  2) {ruta_g2}")
print(f"  3) {ruta_g3}")
print("=================================================================")