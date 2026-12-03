import unittest
from unittest.mock import MagicMock
from fastapi import Request, HTTPException
from server.auth.password import check_password, set_password, _rate_limiter


class TestProxyDoS(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        # Set a password for testing
        set_password("correct-password")
        # Clear rate limiter state
        _rate_limiter.failed_attempts.clear()
        _rate_limiter.blocked_ips.clear()

    async def test_proxy_rate_limit_isolation_and_spoof_prevention(self):
        """
        Verify that:
        1. When coming from localhost (Proxy), we identify client by the LAST IP in header (Real Client).
        2. We do NOT block the Proxy IP.
        3. Spoofed IPs at the beginning of the header are ignored (prevents bypass).
        """
        proxy_ip = "127.0.0.1"
        attacker_ip = "203.0.113.66"
        attacker_spoofed_ip = "1.1.1.1"  # Attacker tries to pretend to be this
        innocent_ip = "198.51.100.1"

        # 1. Attacker attacks through the proxy
        # Header: Spoofed, RealIP (Proxy appends RealIP)
        attacker_req = MagicMock(spec=Request)
        attacker_req.client.host = proxy_ip
        # Mock headers correctly (case-insensitive in FastAPI but dict in Mock)
        # Mock headers.get behavior
        attacker_req.headers.get.side_effect = lambda k: (
            f"{attacker_spoofed_ip}, {attacker_ip}" if k == "x-forwarded-for" else None
        )

        # Attacker fails 5 times (LIMIT)
        for _ in range(5):
            with self.assertRaises(HTTPException) as cm:
                await check_password(x_password="wrong", request=attacker_req)
            self.assertEqual(cm.exception.status_code, 401)

        # 6th time Attacker should be blocked (429)
        with self.assertRaises(HTTPException) as cm:
            await check_password(x_password="wrong", request=attacker_req)
        self.assertEqual(cm.exception.status_code, 429)

        # CHECK: The BLOCKED IP should be attacker_ip (Real), NOT attacker_spoofed_ip
        # And NOT proxy_ip
        self.assertIn(attacker_ip, _rate_limiter.blocked_ips)
        self.assertNotIn(attacker_spoofed_ip, _rate_limiter.blocked_ips)
        self.assertNotIn(proxy_ip, _rate_limiter.blocked_ips)

        # 2. Innocent user comes through SAME proxy
        innocent_req = MagicMock(spec=Request)
        innocent_req.client.host = proxy_ip
        innocent_req.headers.get.side_effect = lambda k: (
            f"{innocent_ip}" if k == "x-forwarded-for" else None
        )

        # Innocent user should NOT be blocked
        result = await check_password(
            x_password="correct-password", request=innocent_req
        )
        self.assertTrue(result)


if __name__ == "__main__":
    unittest.main()
