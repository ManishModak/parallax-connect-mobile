import unittest
import time
from unittest.mock import MagicMock
from fastapi import Request, HTTPException
from server.auth.password import check_password, set_password, _rate_limiter


class TestRateLimiter(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        # Set a password for testing
        set_password("correct-password")
        # Clear rate limiter state
        _rate_limiter.failed_attempts.clear()
        _rate_limiter.blocked_ips.clear()

    async def test_successful_login(self):
        req = MagicMock(spec=Request)
        req.client.host = "1.2.3.4"
        req.headers.get.return_value = None

        # Should succeed
        result = await check_password(x_password="correct-password", request=req)
        self.assertTrue(result)

        # Should not have recorded any failure
        self.assertNotIn("1.2.3.4", _rate_limiter.failed_attempts)

    async def test_failed_login_rate_limit(self):
        req = MagicMock(spec=Request)
        req.client.host = "5.6.7.8"
        req.headers.get.return_value = None

        # Fail 5 times (LIMIT)
        for _ in range(5):
            with self.assertRaises(HTTPException) as cm:
                await check_password(x_password="wrong", request=req)
            self.assertEqual(cm.exception.status_code, 401)

        # 6th time should be 429
        with self.assertRaises(HTTPException) as cm:
            await check_password(x_password="wrong", request=req)
        self.assertEqual(cm.exception.status_code, 429)
        self.assertIn("Too many failed attempts", cm.exception.detail)

        # Even correct password should be blocked now
        with self.assertRaises(HTTPException) as cm:
            await check_password(x_password="correct-password", request=req)
        self.assertEqual(cm.exception.status_code, 429)

    async def test_block_expiry(self):
        req = MagicMock(spec=Request)
        req.client.host = "9.10.11.12"
        req.headers.get.return_value = None

        # Manually block with a future timestamp
        future_time = time.time() + 300
        _rate_limiter.blocked_ips["9.10.11.12"] = future_time

        # Verify blocked
        with self.assertRaises(HTTPException) as cm:
            await check_password(x_password="correct-password", request=req)
        self.assertEqual(cm.exception.status_code, 429)

        # Set block time to the past
        past_time = time.time() - 1
        _rate_limiter.blocked_ips["9.10.11.12"] = past_time

        # Should not be blocked anymore
        result = await check_password(x_password="correct-password", request=req)
        self.assertTrue(result)

        # Verify it was cleaned up
        self.assertNotIn("9.10.11.12", _rate_limiter.blocked_ips)

    async def test_rate_limiter_cleanup(self):
        # Setup old data
        old_ip = "100.1.1.1"
        recent_ip = "200.2.2.2"
        now = time.time()

        # Insert old failure (2 hours ago)
        _rate_limiter.failed_attempts[old_ip] = (1, now - 7200)
        # Insert recent failure
        _rate_limiter.failed_attempts[recent_ip] = (1, now)

        # Insert expired block
        _rate_limiter.blocked_ips[old_ip] = now - 100

        # Run cleanup
        _rate_limiter.cleanup()

        # Verify
        self.assertNotIn(old_ip, _rate_limiter.failed_attempts)
        self.assertIn(recent_ip, _rate_limiter.failed_attempts)
        self.assertNotIn(old_ip, _rate_limiter.blocked_ips)

    async def test_spoofing_attempt_direct_connection(self):
        """
        If a request comes directly (not from localhost), any X-Forwarded-For header
        should be IGNORED to prevent spoofing.
        """
        attacker_ip = "192.168.1.66"
        spoofed_ip = "8.8.8.8"

        req = MagicMock(spec=Request)
        req.client.host = attacker_ip
        req.headers.get.side_effect = lambda k: (
            spoofed_ip if k == "x-forwarded-for" else None
        )

        # Fail 5 times
        for _ in range(5):
            with self.assertRaises(HTTPException):
                await check_password(x_password="wrong", request=req)

        # 6th time -> Blocked
        with self.assertRaises(HTTPException) as cm:
            await check_password(x_password="wrong", request=req)
        self.assertEqual(cm.exception.status_code, 429)

        # Verify ATTACKER IP is blocked, NOT Spoofed IP
        self.assertIn(attacker_ip, _rate_limiter.blocked_ips)
        self.assertNotIn(spoofed_ip, _rate_limiter.blocked_ips)


if __name__ == "__main__":
    unittest.main()
