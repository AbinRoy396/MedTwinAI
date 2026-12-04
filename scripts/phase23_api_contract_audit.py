"""Print the active FastAPI route and OpenAPI surface for the current environment."""
import json

from app.main import app


def run():
    schema = app.openapi()
    routes = []
    for path, methods in sorted(schema["paths"].items()):
        for method, operation in sorted(methods.items()):
            if method.lower() in {"get", "post", "put", "patch", "delete", "options", "head"}:
                routes.append({
                    "method": method.upper(),
                    "path": path,
                    "operation_id": operation.get("operationId"),
                    "summary": operation.get("summary"),
                    "security": operation.get("security"),
                    "request_body_required": operation.get("requestBody", {}).get("required", False),
                    "request_media_types": sorted(
                        operation.get("requestBody", {}).get("content", {})
                    ),
                    "responses": sorted(operation.get("responses", {})),
                })
    return {
        "application_title": schema.get("info", {}).get("title"),
        "application_version": schema.get("info", {}).get("version"),
        "document_api_flag": __import__("os").getenv("MEDTWIN_DOCUMENT_API"),
        "path_count": len(schema["paths"]),
        "operation_count": len(routes),
        "security_schemes": schema.get("components", {}).get("securitySchemes", {}),
        "global_security": schema.get("security"),
        "operations": routes,
    }


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
