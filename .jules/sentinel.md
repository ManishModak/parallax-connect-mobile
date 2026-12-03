## 2024-05-24 - Information Leakage in Error Handling
**Vulnerability:** The `handle_service_error` function in `server/utils/error_handler.py` was exposing raw exception messages to API clients in the `detail` field. This could leak sensitive internal information such as file paths, database connection strings, or internal IP addresses if an exception occurred.
**Learning:** Default error handlers often prioritize developer convenience (showing the full error) over security. Explicit checks for `DEBUG_MODE` or environment type are crucial to sanitize errors in production.
**Prevention:** Always wrap error details in a conditional block that checks if the environment is production. If so, return a generic error message (e.g., "An unexpected error occurred") and log the full details securely on the server side.

## 2025-12-25 - Memory Exhaustion in FastAPI UploadFile
**Vulnerability:** Unbounded memory consumption when reading uploaded files. `await file.read()` loads the entire file into RAM, bypassing spooling benefits if the file is large.
**Learning:** `MAX_IMAGE_BYTES` check was performed *after* reading the file, rendering it ineffective against memory exhaustion DoS.
**Prevention:** Always read uploaded files in chunks and enforce size limits incrementally.

## 2025-01-20 - Proxy DoS & IP Spoofing in Rate Limiter
**Vulnerability:** The rate limiter relied solely on `request.client.host`, causing all users behind a reverse proxy (like Ngrok or Nginx) to share the same IP, leading to a denial of service if one user triggered the limit. A naive fix of blindly trusting `X-Forwarded-For` would have introduced an IP spoofing vulnerability.
**Learning:** `X-Forwarded-For` cannot be trusted unless the immediate upstream source is trusted (e.g., localhost). When trusting a proxy, the *last* IP in the list (appended by the proxy) is the reliable one, whereas the *first* IP is easily spoofed by the client.
**Prevention:** Implement `get_client_ip` logic that only parses `X-Forwarded-For` if the request originates from a trusted proxy (e.g., localhost). When parsing, always use the last IP in the list to identify the connecting client.
