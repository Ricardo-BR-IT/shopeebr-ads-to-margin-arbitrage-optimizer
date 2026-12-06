# ShopeeBR Ads-to-Margin Arbitrage Optimizer (SHOPEE)

Automates real-time ad spend adjustment by calculating the 'True Net Margin' per SKU after deducting the 14% commission, 6% FSS fee, fixed item tax, and current ad-spend-per-order, preventing negative-margin sales.

- **Live Cloud Console & OAuth Install:** https://www.cronorio.com.br/platform-hub/apps/shopee/shopeebr-ads-to-margin-arbitrage-optimizer
- **REST Execution Endpoint:** `https://www.cronorio.com.br/platform-hub/api/shopee/shopeebr-ads-to-margin-arbitrage-optimizer/execute`
- **Webhook Receiver:** `https://www.cronorio.com.br/platform-hub/webhooks/shopee/shopeebr-ads-to-margin-arbitrage-optimizer`
- **Commercial License (Stripe / PIX):** https://www.cronorio.com.br/venture-studio/apps/shopeebr-ads-to-margin-arbitrage-optimizer/checkout.php?plan=Pro&amount=79

## Run Tests Locally
```bash
pytest test_handler.py -v
```
