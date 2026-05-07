import json
import anthropic
import requests

API_BASE = "http://localhost:5000/api"
MODEL = "claude-sonnet-4-20250514"
LOW_STOCK_THRESHOLD = 0.15

client = anthropic.Anthropic()


def get_inventory() -> list:
    response = requests.get(f"{API_BASE}/products", timeout=10)
    response.raise_for_status()
    return response.json()


def identify_low_stock(products: list) -> list:
    system_prompt = (
        "You are a warehouse inventory manager. Analyze the inventory data. "
        "Identify items below 15% stock. For each, calculate the adjustment needed to fill to max stock. "
        "Return a JSON array of objects with sku, name, current_stock, max_stock, and adjustment. "
        "Return only the JSON, no other text."
    )

    response = client.messages.create(
        model=MODEL,
        max_tokens=1024,
        system=system_prompt,
        messages=[
            {"role": "user", "content": json.dumps(products, indent=2)}
        ],
    )

    raw = response.content[0].text.strip()
    # Strip markdown code fences if present
    if raw.startswith("```"):
        raw = raw.split("\n", 1)[-1]  # drop the opening fence line
        raw = raw.rsplit("```", 1)[0].strip()  # drop the closing fence

    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        # Claude returned plain text (e.g. "All stock is healthy") — no items to restock
        return []


def restock_item(sku: str, adjustment: int) -> dict:
    payload = {
        "adjustment": adjustment,
        "reason": "Auto-reorder: scheduled replenishment",
    }
    response = requests.patch(
        f"{API_BASE}/products/{sku}/stock",
        json=payload,
        headers={"Content-Type": "application/json"},
        timeout=10,
    )
    response.raise_for_status()
    return response.json()


def main():
    print("Fetching inventory...")
    products = get_inventory()
    print(f"Retrieved {len(products)} products.\n")

    print("Analyzing stock levels with Claude...")
    low_stock_items = identify_low_stock(products)

    if not low_stock_items:
        print("All stock levels healthy. No action needed.")
        return

    print(f"Found {len(low_stock_items)} item(s) below 15% stock. Restocking...\n")

    restocked = []
    errors = []

    for item in low_stock_items:
        sku = item["sku"]
        name = item["name"]
        adjustment = item["adjustment"]
        current = item["current_stock"]
        maximum = item["max_stock"]

        try:
            restock_item(sku, adjustment)
            restocked.append(item)
            print(f"  Restocked {name} ({sku}): +{adjustment} units ({current} -> {current + adjustment}/{maximum})")
        except requests.HTTPError as e:
            errors.append((sku, str(e)))
            print(f"  Failed to restock {name} ({sku}): HTTP {e.response.status_code}")
        except Exception as e:
            errors.append((sku, str(e)))
            print(f"  Failed to restock {name} ({sku}): {e}")

    print(f"\nSummary: {len(restocked)} item(s) restocked, {len(errors)} error(s).")


if __name__ == "__main__":
    try:
        main()
    except requests.exceptions.ConnectionError:
        print("Error: Could not connect to the inventory API. Is the server running?")
    except requests.exceptions.HTTPError as e:
        print(f"Error: API returned {e.response.status_code}.")
    except requests.exceptions.Timeout:
        print("Error: Request timed out.")
    except anthropic.APIConnectionError:
        print("Error: Could not connect to the Anthropic API. Check your internet connection.")
    except anthropic.AuthenticationError:
        print("Error: Invalid API key. Check your ANTHROPIC_API_KEY environment variable.")
    except anthropic.APIError as e:
        print(f"Anthropic API error: {e}")
