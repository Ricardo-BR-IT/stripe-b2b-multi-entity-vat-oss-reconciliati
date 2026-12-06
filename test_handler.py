import pytest
from decimal import Decimal
from handler import execute_action, handle_webhook


def test_calculate_cross_border_vat_default_payload():
    """Test calculate_cross_border_vat with the default sample payload and verify exact numeric invariants."""
    payload = {
        "subsidiary_id": "sub_eu_holding_9981",
        "stripe_balance_transaction_id": "txn_3MxyzQ82V9s7001",
        "customer_country": "DE",
        "customer_tax_id": "DE123456789",
        "invoice_amount_cents": 29900,
        "apply_reverse_charge": True
    }
    tenant_ctx = {"access_token": "secret_token_123", "tenant_id": "tenant_alpha"}

    result = execute_action("calculate_cross_border_vat", payload, tenant_ctx)

    assert result["status"] == "success"
    assert result["action"] == "calculate_cross_border_vat"
    assert result["subsidiary_id"] == "sub_eu_holding_9981"
    assert result["customer_country"] == "DE"
    assert result["invoice_amount_cents"] == 29900
    assert result["total_amount_eur"] == 299.00
    assert result["reverse_charge_applied"] is True
    assert result["net_amount_eur"] == 299.00
    assert result["vat_amount_eur"] == 0.00
    assert result["effective_vat_rate"] == 0.00
    assert result["stripe_sync_status"] == "authenticated_ready_sync"
    assert result["oss_compliance"]["threshold_exceeded"] is True


def test_secondary_actions_and_edge_cases():
    """Test secondary actions (verify_local_tax_id, reconcile_multi_entity_payout) and unsupported action routing."""
    tenant_ctx = {"tenant_id": "tenant_beta"}

    # 1. verify_local_tax_id with Brazilian CNPJ valid check
    br_payload = {
        "customer_country": "BR",
        "customer_tax_id": "11.222.333/0001-81"
    }
    br_result = execute_action("verify_local_tax_id", br_payload, tenant_ctx)
    assert br_result["status"] == "success"
    assert br_result["action"] == "verify_local_tax_id"
    assert br_result["validation_mechanism"] == "mod_11_checksum"
    assert br_result["is_valid"] is False  # Fake formatted string fails mod-11 checksum

    # 2. reconcile_multi_entity_payout
    payout_payload = {
        "subsidiary_id": "sub_fr_holding_102",
        "stripe_balance_transaction_id": "txn_123456789",
        "invoice_amount_cents": 50000,
        "stripe_fee_cents": 1500,
        "fx_rate": "1.10"
    }
    payout_result = execute_action("reconcile_multi_entity_payout", payout_payload, tenant_ctx)
    assert payout_result["status"] == "success"
    assert payout_result["action"] == "reconcile_multi_entity_payout"
    breakdown = payout_result["financial_breakdown"]
    assert breakdown["gross_amount_eur"] == 500.00
    assert breakdown["stripe_fee_eur"] == 15.00
    assert breakdown["net_amount_eur"] == 485.00
    assert breakdown["fx_rate_applied"] == 1.10
    assert breakdown["converted_payout_target_currency"] == 533.50

    # 3. Unsupported action fallback mapping to default cross-border VAT calculation
    unsupported_result = execute_action("unknown_action_type", {"invoice_amount_cents": 1000}, tenant_ctx)
    assert unsupported_result["status"] == "unsupported_action"
    assert unsupported_result["action"] == "unknown_action_type"
    assert "data" in unsupported_result
    assert unsupported_result["data"]["status"] == "success"


def test_handle_webhook_integration():
    """Test handle_webhook with a realistic stripe webhook event payload and verify handled is True."""
    tenant_ctx = {"access_token": "token_xyz", "tenant_id": "tenant_gamma"}
    stripe_payload = {
        "id": "evt_1MxyzQ82V9s7001",
        "object": "event",
        "type": "charge.succeeded",
        "data": {
            "object": {
                "subsidiary_id": "sub_nl_holding_777",
                "stripe_balance_transaction_id": "txn_charge_999",
                "invoice_amount_cents": 12345,
                "stripe_fee_cents": 350,
                "fx_rate": "1.00"
            }
        }
    }

    response = handle_webhook("charge.succeeded", stripe_payload, tenant_ctx)

    assert response["handled"] is True
    assert response["event_type"] == "charge.succeeded"
    assert response["mapped_action"] == "reconcile_multi_entity_payout"
    assert "processed_at" in response
    
    exec_result = response["execution_result"]
    assert exec_result["status"] == "success"
    assert exec_result["action"] == "reconcile_multi_entity_payout"
    assert exec_result["subsidiary_id"] == "sub_nl_holding_777"
    assert exec_result["financial_breakdown"]["gross_amount_eur"] == 123.45


def test_boundary_zero_and_invalid_values():
    """Test boundary conditions, zero values, negative scenarios, and type validation in tenant/payload contexts."""
    tenant_ctx = {}

    # Zero amount edge case
    zero_payload = {
        "invoice_amount_cents": 0,
        "customer_country": "FR",
        "customer_tax_id": "",
        "apply_reverse_charge": False,
        "cumulative_oss_sales_eur": 0.0
    }
    res = execute_action("calculate_cross_border_vat", zero_payload, tenant_ctx)
    assert res["status"] == "success"
    assert res["total_amount_eur"] == 0.00
    assert res["net_amount_eur"] == 0.00
    assert res["vat_amount_eur"] == 0.00
    assert res["oss_compliance"]["threshold_exceeded"] is False
    assert res["stripe_sync_status"] == "skipped_offline"

    # Invalid payload/tenant_ctx types raising ValueError
    with pytest.raises(ValueError, match="Payload and tenant_ctx must be valid dictionaries."):
        execute_action("calculate_cross_border_vat", "not_a_dict", {})  # type: ignore

    with pytest.raises(ValueError, match="Payload and tenant_ctx must be valid dictionaries."):
        execute_action("calculate_cross_border_vat", {}, "not_a_dict")  # type: ignore