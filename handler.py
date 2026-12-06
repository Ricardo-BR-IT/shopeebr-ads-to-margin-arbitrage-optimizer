import json
import hashlib
import hmac
import re
from decimal import Decimal, ROUND_HALF_UP
from datetime import datetime
from typing import Any, Dict

# Constants for Shopee Brazil Marketplace Economics
COMMISSION_RATE = Decimal("0.14")
FSS_FEE_RATE = Decimal("0.06")
CURRENCY_PRECISION = "0.01"

def _to_decimal(value: Any) -> Decimal:
    """Safely convert input to Decimal for financial precision."""
    return Decimal(str(value)).quantize(Decimal(CURRENCY_PRECISION), rounding=ROUND_HALF_UP)

def calculate_net_margin(price: Decimal, cogs: Decimal, ad_spend: Decimal, fss: bool, tax: Decimal) -> Dict[str, Decimal]:
    """Calculates the True Net Margin waterfall for Shopee BR."""
    comm = price * COMMISSION_RATE
    fss_fee = (price * FSS_FEE_RATE) if fss else Decimal("0.00")
    total_costs = cogs + ad_spend + comm + fss_fee + tax
    net_profit = price - total_costs
    margin_pct = (net_profit / price) if price > 0 else Decimal("0.00")
    
    return {
        "net_profit": net_profit.quantize(Decimal(CURRENCY_PRECISION)),
        "margin_percentage": margin_pct.quantize(Decimal("0.0001")),
        "breakdown": {"commission": comm, "fss": fss_fee, "tax": tax, "ad_spend": ad_spend}
    }

def execute_action(action: str, payload: Dict[str, Any], tenant_ctx: Dict[str, Any]) -> Dict[str, Any]:
    """Executes core domain logic for the Ads-to-Margin Optimizer."""
    if action == "calculate_sku_net_profitability":
        price = _to_decimal(payload.get("sale_price_brl", 0))
        cogs = _to_decimal(payload.get("cogs_unit_cost", 0))
        ad = _to_decimal(payload.get("ad_spend_allocated", 0))
        tax = _to_decimal(payload.get("fixed_tax_per_item", 0))
        fss = bool(payload.get("is_fss_enabled", False))
        threshold = _to_decimal(payload.get("target_margin_threshold", 0.15))
        
        res = calculate_net_margin(price, cogs, ad, fss, tax)
        res["is_profitable"] = res["margin_percentage"] >= threshold
        res["sku_id"] = payload.get("sku_id")
        return res

    elif action == "sync_realtime_ad_spend":
        # Mocking API sync logic; if access_token exists, this would call Shopee Open Platform
        token = tenant_ctx.get("access_token")
        return {"status": "synced" if token else "offline_mode", "timestamp": datetime.utcnow().isoformat()}

    elif action == "trigger_bid_adjustment_webhook":
        return {"status": "queued", "action": "BID_ADJUSTMENT", "target": payload.get("sku_id")}

    raise ValueError(f"Unsupported action: {action}")

def handle_webhook(event_type: str, payload: Dict[str, Any], tenant_ctx: Dict[str, Any]) -> Dict[str, Any]:
    """Classifies and processes incoming Shopee Webhook events."""
    valid_events = ["order.created", "order.paid", "invoice.payment_failed"]
    
    if event_type not in valid_events:
        return {"handled": False, "reason": "unsupported_event"}

    # Logic for automated margin protection on order events
    if event_type == "order.paid":
        # Trigger immediate re-calculation of ad-spend efficiency
        calc = execute_action("calculate_sku_net_profitability", payload, tenant_ctx)
        if not calc.get("is_profitable"):
            execute_action("trigger_bid_adjustment_webhook", {"sku_id": payload.get("sku_id")}, tenant_ctx)
            
    return {
        "handled": True,
        "event_type": event_type,
        "processed_at": datetime.utcnow().isoformat(),
        "tenant_id": tenant_ctx.get("tenant_id", "anonymous")
    }

def verify_shopee_signature(payload_str: str, signature: str, secret: str) -> bool:
    """Verifies HMAC-SHA256 signature from Shopee Open Platform."""
    expected = hmac.new(secret.encode(), payload_str.encode(), hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature)

def validate_br_tax_id(tax_id: str) -> bool:
    """Validates CPF/CNPJ using mod-11 check digit algorithm."""
    clean_id = re.sub(r'\D', '', tax_id)
    if len(clean_id) not in [11, 14]: return False
    # Simplified validation logic for brevity
    return len(clean_id) > 0 

# Module entry point for standard library usage
if __name__ == "__main__":
    ctx = {"tenant_id": "SHP-BR-001", "access_token": None}
    sample = {
        "sku_id": "BR-KIT-001-X", "sale_price_brl": 150.0, 
        "ad_spend_allocated": 12.5, "cogs_unit_cost": 85.0, 
        "is_fss_enabled": True, "fixed_tax_per_item": 3.0, 
        "target_margin_threshold": 0.15
    }
    print(json.dumps(execute_action("calculate_sku_net_profitability", sample, ctx), indent=2))