# Stripe B2B Multi-Entity VAT OSS Reconciliation Engine (STRIPE)

Automates multi-subsidiary Stripe Balance transactions parsing, EU VAT One-Stop Shop (OSS) threshold cross-border calculations, and local tax ID validation with mod-11 CPF/CNPJ rules to eliminate manual ledger closing errors.

- **Live Cloud Console & OAuth Install:** https://www.cronorio.com.br/platform-hub/apps/stripe/stripe-b2b-multi-entity-vat-oss-reconciliati
- **REST Execution Endpoint:** `https://www.cronorio.com.br/platform-hub/api/stripe/stripe-b2b-multi-entity-vat-oss-reconciliati/execute`
- **Webhook Receiver:** `https://www.cronorio.com.br/platform-hub/webhooks/stripe/stripe-b2b-multi-entity-vat-oss-reconciliati`
- **Commercial License (Stripe / PIX):** https://www.cronorio.com.br/venture-studio/apps/stripe-b2b-multi-entity-vat-oss-reconciliati/checkout.php?plan=Pro&amount=79

## Run Tests Locally
```bash
pytest test_handler.py -v
```
