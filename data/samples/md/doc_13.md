Version: 0.9 draft, to be reviewed
Owner: Platform Engineering

## Overview
The Inventory API exposes stock levels and allows stock reservations for downstream systems.

## Endpoints
- GET /v1/items: list items, with paging.
- GET /v1/items/{id}: fetch a single item.
- GET /v1/locations: list warehouse locations. (Added in draft, not yet agreed.)
- POST /v1/reservations: reserve a quantity of an item for an order.

## Data model
items(id, sku, quantity, location)
reservations(id, item_id, quantity, order_ref, created_at)

## Authentication
OAuth2 client credentials. Tokens expire after one hour.

## Limits
Rate limit: 200 requests per minute per client. To be confirmed with the infrastructure team.

## Errors
400 for invalid payloads, 404 for unknown items, 409 when a reservation exceeds available stock.
