import pytest
from decimal import Decimal
from handler import execute_action, handle_webhook

@pytest.fixture
def base_ctx():
    return {"tenant_id": "SHP-BR-001", "access_token": "valid_token_123"}

def test_calculate_sku_net_profitability_logic():
    """Verifies exact numeric invariants for the primary profitability calculation."""
    payload = {
        "sku_id": "BR-KIT-001-X",
        "sale_price_brl": 150.0,
        "ad_spend_allocated": 12.5,
        "cogs_unit_cost": 85.0,
        "is_fss_enabled": True,
        "fixed_tax_per_item": 3.0,
        "target_margin_threshold": 0.15
    }
    result = execute_action("calculate_sku_net_profitability", payload, {})
    
    # 150 * 0.14 = 21.00 (Comm)
    # 150 * 0.06 = 9.00 (FSS)
    # Total Costs = 85 + 12.5 + 21 + 9 + 3 = 130.50
    # Net Profit = 150 - 130.50 = 19.50
    # Margin = 19.50 / 150 = 0.1300
    assert result["net_profit"] == Decimal("19.50")
    assert result["margin_percentage"] == Decimal("0.1300")
    assert result["is_profitable"] is False
    assert result["breakdown"]["commission"] == Decimal("21.00")

def test_sync_realtime_ad_spend_states(base_ctx):
    """Verifies state transitions for sync action based on token presence."""
    # Test with token
    res_synced = execute_action("sync_realtime_ad_spend", {}, base_ctx)
    assert res_synced["status"] == "synced"
    
    # Test without token
    res_offline = execute_action("sync_realtime_ad_spend", {}, {"tenant_id": "test"})
    assert res_offline["status"] == "offline_mode"

def test_webhook_event_handling(base_ctx):
    """Verifies order.paid event triggers margin protection logic."""
    payload = {
        "sku_id": "LOW-MARGIN-SKU",
        "sale_price_brl": 10.0,
        "cogs_unit_cost": 9.0,
        "ad_spend_allocated": 2.0,
        "is_fss_enabled": False,
        "fixed_tax_per_item": 0.0,
        "target_margin_threshold": 0.10
    }
    
    # order.paid should trigger bid adjustment if unprofitable
    response = handle_webhook("order.paid", payload, base_ctx)
    assert response["handled"] is True
    assert response["event_type"] == "order.paid"
    
    # Test unsupported event
    unsupported = handle_webhook("order.cancelled", {}, base_ctx)
    assert unsupported["handled"] is False
    assert unsupported["reason"] == "unsupported_event"

def test_boundary_and_invalid_values():
    """Verifies resilience against zero values and unsupported actions."""
    # Zero price should not raise ZeroDivisionError
    zero_payload = {"sale_price_brl": 0, "cogs_unit_cost": 0}
    res = execute_action("calculate_sku_net_profitability", zero_payload, {})
    assert res["margin_percentage"] == Decimal("0.0000")
    
    # Unsupported action
    with pytest.raises(ValueError, match="Unsupported action"):
        execute_action("invalid_action", {}, {})

def test_bid_adjustment_trigger():
    """Verifies the trigger_bid_adjustment_webhook payload structure."""
    payload = {"sku_id": "SKU-999"}
    res = execute_action("trigger_bid_adjustment_webhook", payload, {})
    assert res["status"] == "queued"
    assert res["target"] == "SKU-999"
    assert res["action"] == "BID_ADJUSTMENT"

def test_precision_rounding():
    """Ensures financial calculations adhere to 0.01 precision."""
    # 10.555 -> 10.56
    payload = {
        "sale_price_brl": 10.555,
        "cogs_unit_cost": 0,
        "ad_spend_allocated": 0,
        "fixed_tax_per_item": 0
    }
    res = execute_action("calculate_sku_net_profitability", payload, {})
    # 10.56 - (10.56 * 0.14) = 10.56 - 1.48 = 9.08
    assert res["net_profit"] == Decimal("9.08")