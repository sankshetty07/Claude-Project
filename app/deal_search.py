"""
deal_search.py — Search for travel deals using SerpAPI.

Provides three search functions:
  - search_hotels()  → Google Hotels engine (structured: name, price, rating)
  - search_flights() → Google Search engine  (organic results for flight queries)
  - search_bundles() → Google Search engine  (vacation package organic results)

Each function returns a list of up to 3 result dicts, or a single-element list
containing {"error": "..."} if the call fails.
"""

from datetime import date


# ---------------------------------------------------------------------------
# Hotels
# ---------------------------------------------------------------------------

def search_hotels(destination: str, check_in: date, check_out: date, api_key: str) -> list:
    """
    Return up to 3 hotel results via the Google Hotels SerpAPI engine.
    Result keys: name, rating, reviews, price_per_night, nights, link, type
    """
    try:
        from serpapi import GoogleSearch

        nights = max((check_out - check_in).days, 1)
        params = {
            "engine": "google_hotels",
            "q": destination,
            "check_in_date": check_in.strftime("%Y-%m-%d"),
            "check_out_date": check_out.strftime("%Y-%m-%d"),
            "api_key": api_key,
            "hl": "en",
            "gl": "us",
            "currency": "USD",
        }
        data = GoogleSearch(params).get_dict()

        # SerpAPI wraps hotel cards under "properties"
        properties = data.get("properties", [])
        out = []
        for h in properties[:3]:
            rate = h.get("rate_per_night", {})
            out.append({
                "type": "hotel",
                "name": h.get("name", ""),
                "rating": h.get("overall_rating"),
                "reviews": h.get("reviews"),
                "price_per_night": rate.get("lowest", ""),
                "nights": nights,
                "link": h.get("link", "") or h.get("serpapi_property_details_link", ""),
                "thumbnail": h.get("thumbnail", ""),
            })
        if not out:
            out.append({"type": "hotel", "empty": True})
        return out

    except Exception as exc:
        return [{"type": "hotel", "error": str(exc)}]


# ---------------------------------------------------------------------------
# Flights
# ---------------------------------------------------------------------------

def search_flights(destination: str, depart_date: date, return_date: date, api_key: str) -> list:
    """
    Return up to 3 flight-related organic search results.
    Result keys: title, source, snippet, link, type
    """
    try:
        from serpapi import GoogleSearch

        month_year = depart_date.strftime("%B %Y")
        query = f"cheap flights to {destination} {month_year} round trip"
        params = {
            "engine": "google",
            "q": query,
            "api_key": api_key,
            "hl": "en",
            "gl": "us",
            "num": "10",
        }
        data = GoogleSearch(params).get_dict()

        results = []

        # Prefer flight-specific widgets if present (Google sometimes returns these)
        for item in data.get("organic_results", [])[:6]:
            source = item.get("source", "").lower()
            title = item.get("title", "").lower()
            # Prefer known flight sites
            if any(s in source for s in ["expedia", "kayak", "google flights",
                                          "skyscanner", "cheapflights", "priceline",
                                          "orbitz", "travelocity", "momondo"]):
                results.append({
                    "type": "flight",
                    "title": item.get("title", ""),
                    "source": item.get("source", ""),
                    "snippet": item.get("snippet", ""),
                    "link": item.get("link", ""),
                })

        # Fall back to first 3 organic results if not enough branded ones
        if len(results) < 3:
            for item in data.get("organic_results", []):
                r = {
                    "type": "flight",
                    "title": item.get("title", ""),
                    "source": item.get("source", ""),
                    "snippet": item.get("snippet", ""),
                    "link": item.get("link", ""),
                }
                if r not in results:
                    results.append(r)
                if len(results) >= 3:
                    break

        if not results:
            results.append({"type": "flight", "empty": True})
        return results[:3]

    except Exception as exc:
        return [{"type": "flight", "error": str(exc)}]


# ---------------------------------------------------------------------------
# Vacation packages / bundles
# ---------------------------------------------------------------------------

def search_bundles(destination: str, start_date: date, end_date: date, api_key: str) -> list:
    """
    Return up to 3 vacation package / bundle search results.
    Result keys: title, source, snippet, link, type
    """
    try:
        from serpapi import GoogleSearch

        nights = max((end_date - start_date).days, 1)
        month_year = start_date.strftime("%B %Y")
        query = (
            f"all inclusive vacation package {destination} "
            f"{month_year} {nights} nights flight hotel deal"
        )
        params = {
            "engine": "google",
            "q": query,
            "api_key": api_key,
            "hl": "en",
            "gl": "us",
            "num": "10",
        }
        data = GoogleSearch(params).get_dict()

        results = []
        for item in data.get("organic_results", []):
            source = item.get("source", "").lower()
            title = item.get("title", "").lower()
            # Prefer known travel/package sites
            if any(s in source for s in ["expedia", "travelocity", "costco", "costcotravel",
                                          "apple vacations", "funjet", "sunwing", "vacation",
                                          "cheap caribbean", "tripadvisor", "hotels.com",
                                          "orbitz", "priceline", "booking.com", "package"]):
                results.append({
                    "type": "bundle",
                    "title": item.get("title", ""),
                    "source": item.get("source", ""),
                    "snippet": item.get("snippet", ""),
                    "link": item.get("link", ""),
                })

        # Top-up with any organic results
        if len(results) < 3:
            for item in data.get("organic_results", []):
                r = {
                    "type": "bundle",
                    "title": item.get("title", ""),
                    "source": item.get("source", ""),
                    "snippet": item.get("snippet", ""),
                    "link": item.get("link", ""),
                }
                if r not in results:
                    results.append(r)
                if len(results) >= 3:
                    break

        if not results:
            results.append({"type": "bundle", "empty": True})
        return results[:3]

    except Exception as exc:
        return [{"type": "bundle", "error": str(exc)}]
