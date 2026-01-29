## 2024-05-24 - Information Leakage in Error Handling
**Vulnerability:** The `handle_service_error` function in `server/utils/error_handler.py` was exposing raw exception messages to API clients in the `detail` field. This could leak sensitive internal information such as file paths, database connection strings, or internal IP addresses if an exception occurred.
**Learning:** Default error handlers often prioritize developer convenience (showing the full error) over security. Explicit checks for `DEBUG_MODE` or environment type are crucial to sanitize errors in production.
**Prevention:** Always wrap error details in a conditional block that checks if the environment is production. If so, return a generic error message (e.g., "An unexpected error occurred") and log the full details securely on the server side.

## 2025-12-25 - Memory Exhaustion in FastAPI UploadFile
**Vulnerability:** Unbounded memory consumption when reading uploaded files. `await file.read()` loads the entire file into RAM, bypassing spooling benefits if the file is large.
**Learning:** `MAX_IMAGE_BYTES` check was performed *after* reading the file, rendering it ineffective against memory exhaustion DoS.
**Prevention:** Always read uploaded files in chunks and enforce size limits incrementally.

## 2025-02-14 - Proxy-Induced Denial of Service (DoS)
**Vulnerability:** The rate limiting logic in `server/auth/password.py` relied solely on `request.client.host`. In environments behind a proxy (Load Balancer, Nginx), this IP is the proxy's IP. Consequently, blocking one attacker effectively blocked all legitimate traffic flowing through that proxy.
**Learning:** Default client IP extraction is insufficient for production environments. Applications must explicitly handle `X-Forwarded-For` or use middleware that populates `request.client` correctly based on trusted proxies.
**Prevention:** Implement robust client IP extraction logic that prioritizes `X-Forwarded-For` when `request.client.host` is likely a proxy, or configure the ASGI server (Uvicorn) with `forwarded_allow_ips="*"`.
