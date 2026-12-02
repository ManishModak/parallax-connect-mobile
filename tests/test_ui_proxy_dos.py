import unittest
from unittest.mock import MagicMock
from fastapi import Request, HTTPException, Header
from server.auth.password import check_password, set_password, _rate_limiter

class TestProxyDoS(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        set_password("correct-password")
        _rate_limiter.failed_attempts.clear()
        _rate_limiter.blocked_ips.clear()

    async def test_proxy_dos_vulnerability(self):
        """
        Test that rate limiting correctly distinguishes clients behind a proxy.
        If vulnerable, blocking one client blocks the proxy IP, affecting others.
        """
        proxy_ip = "10.0.0.1"
        attacker_ip = "1.1.1.1"
        victim_ip = "2.2.2.2"

        # 1. Attacker makes 5 failed attempts via Proxy
        attacker_req = MagicMock(spec=Request)
        attacker_req.client.host = proxy_ip
        attacker_req.headers = {"X-Forwarded-For": attacker_ip}

        # Fail 5 times
        for _ in range(5):
            try:
                await check_password(x_password="wrong", request=attacker_req)
            except HTTPException as e:
                # Expect 401 for first 5 attempts
                if e.status_code == 429:
                    # If we hit rate limit early, that's fine for this loop
                    pass

        # Verify Attacker is blocked (should raise 429)
        with self.assertRaises(HTTPException) as cm:
             await check_password(x_password="wrong", request=attacker_req)
        self.assertEqual(cm.exception.status_code, 429)

        # 2. Victim tries to login via SAME Proxy with CORRECT password
        victim_req = MagicMock(spec=Request)
        victim_req.client.host = proxy_ip
        victim_req.headers = {"X-Forwarded-For": victim_ip}

        # Should SUCCEED if fixed.
        # Will FAIL (raise 429) if vulnerable (because proxy_ip is blocked).
        try:
            result = await check_password(x_password="correct-password", request=victim_req)
            self.assertTrue(result)
        except HTTPException as e:
            if e.status_code == 429:
                self.fail(f"DoS Vulnerability confirmed: Victim was blocked because Proxy IP {proxy_ip} was blocked.")
            else:
                raise e

if __name__ == "__main__":
    unittest.main()
