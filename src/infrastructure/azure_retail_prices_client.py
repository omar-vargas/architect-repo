"""
Azure Retail Prices API client – calculadora de precios para servicios Azure.
API: https://prices.azure.com/api/retail/prices
Documentación: https://learn.microsoft.com/rest/api/cost-management/retail-prices/azure-retail-prices
"""

import logging
from urllib.parse import quote

import aiohttp

BASE_URL = "https://prices.azure.com/api/retail/prices"
# Nombres en la API usan "Azure Cognitive Search", no "Azure AI Search"
DEFAULT_SERVICES_TO_QUERY = [
    "Azure Cognitive Search",
    "Virtual Machines",
    "App Service",
    "Azure SQL Database",
    "Storage",
]


async def fetch_retail_prices(
    service_name: str,
    region: str = "eastus",
    *,
    max_items: int = 100,
    session: aiohttp.ClientSession | None = None,
) -> list[dict]:
    """
    Obtiene precios retail para un servicio Azure en una región.
    Filtro OData: serviceName eq 'X' and armRegionName eq 'Y'.
    """
    filter_expr = f"serviceName eq '{service_name}' and armRegionName eq '{region}'"
    url = f"{BASE_URL}?$filter={quote(filter_expr)}"
    items: list[dict] = []
    own_session = session is None
    if own_session:
        session = aiohttp.ClientSession()
    try:
        while url and len(items) < max_items:
            async with session.get(url) as resp:
                if resp.status != 200:
                    break
                data = await resp.json()
            for item in data.get("Items", [])[: max_items - len(items)]:
                items.append(item)
            url = data.get("NextPageLink")
    finally:
        if own_session and session:
            await session.close()
    return items


def format_prices_for_prompt(items: list[dict], service_name: str) -> str:
    """Formatea una lista de precios para inyectar en el prompt del LLM."""
    if not items:
        return f"[Azure Retail API] No hay precios para '{service_name}' en la región indicada.\n"
    lines = [f"Servicio: {service_name}", "SKU / Producto | unitPrice (USD) | unitOfMeasure | type"]
    for x in items[:30]:
        price = x.get("unitPrice", x.get("retailPrice", 0))
        lines.append(
            f"  {x.get('skuName', x.get('productName', ''))} | {price} | {x.get('unitOfMeasure', '')} | {x.get('type', '')}"
        )
    if len(items) > 30:
        lines.append(f"  ... y {len(items) - 30} más.")
    return "\n".join(lines) + "\n"


async def get_pricing_context(
    services: list[str],
    region: str = "eastus",
    max_items_per_service: int = 80,
) -> str:
    """
    Obtiene contexto de precios para varios servicios y lo devuelve como texto para el prompt.
    """
    logger = logging.getLogger(__name__)
    sections = ["=== Contexto de precios (Azure Retail Prices API) ==="]
    async with aiohttp.ClientSession() as session:
        for svc in services:
            try:
                items = await fetch_retail_prices(
                    svc, region, max_items=max_items_per_service, session=session
                )
                sections.append(format_prices_for_prompt(items, svc))
            except Exception as e:
                logger.warning("Azure Retail Prices fetch failed for %s: %s", svc, e)
                sections.append(f"[Error] No se pudieron cargar precios para '{svc}'.\n")
    return "\n".join(sections)
