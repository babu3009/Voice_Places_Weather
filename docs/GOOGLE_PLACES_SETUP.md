# Google Places API (New) v1 Setup

If you see 403 Forbidden from `places.googleapis.com/v1/places:searchNearby`, your API key or project likely isn't configured for Places API (New) Nearby Search. Follow these steps:

- Enable APIs on your GCP project:
  - Places API (New) — a separate API from legacy Places. Search "Places API (New)" in API Library.
  - Distance Matrix API (if you use travel times) or consider Routes API v2 `computeRouteMatrix`.
  - Maps JavaScript API only if you load maps in a browser.
- Ensure billing is enabled on the project.
- Create a Server API key (recommended for backend) and restrict it:
  - Application restrictions: IPs of your server OR None if running locally.
  - API restrictions: Allow Places API (New) and Distance Matrix.
- For Nearby Search specifically, the Places API (New) must be enabled; the legacy "Places API" alone is not sufficient.

## Fallback behavior

When Nearby Search returns 403 (permission/enablement/key-restriction), the app automatically falls back to Text Search (`places:searchText`) with a location bias and then sorts by distance. This keeps metro/POI lookups working, but enabling Nearby Search is still recommended for best ranking and quotas.

## Environment

- Set `GOOGLE_MAPS_API_KEY` in your `.env`.
- If you use IP-restricted keys locally, calls will fail; switch to an unrestricted key for local dev or add your IP.

## Troubleshooting

- 403 PERMISSION_DENIED: Verify API is enabled and key restrictions allow Places API (New).
- 400 INVALID_ARGUMENT: Ensure field masks and request bodies follow v1 schema.
- 429 RESOURCE_EXHAUSTED: You hit quota; check usage and consider adding billing/raising limits.
