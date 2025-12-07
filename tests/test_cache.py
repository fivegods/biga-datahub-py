"""Tests for the cache module."""

from unittest.mock import MagicMock, patch

import pytest

from src.datahub.cache import (
    _get_cache_key,
    clear_sync_cache,
    get_redis_client,
    get_synced_count,
    is_synced_today,
    mark_synced,
)


class TestGetCacheKey:
    """Tests for _get_cache_key function."""

    def test_generates_correct_key(self):
        """Should generate correct cache key format."""
        key = _get_cache_key("000001.SZ", "20231201")
        assert key == "datahub:sync:20231201:000001.SZ"

    def test_different_codes_generate_different_keys(self):
        """Different stock codes should generate different keys."""
        key1 = _get_cache_key("000001.SZ", "20231201")
        key2 = _get_cache_key("600000.SH", "20231201")
        assert key1 != key2

    def test_different_dates_generate_different_keys(self):
        """Different dates should generate different keys."""
        key1 = _get_cache_key("000001.SZ", "20231201")
        key2 = _get_cache_key("000001.SZ", "20231202")
        assert key1 != key2


class TestIsSyncedToday:
    """Tests for is_synced_today function."""

    def test_returns_false_when_not_synced(self):
        """Should return False when stock not synced."""
        mock_client = MagicMock()
        mock_client.exists.return_value = 0

        result = is_synced_today("000001.SZ", client=mock_client)

        assert result is False
        mock_client.exists.assert_called_once()

    def test_returns_true_when_synced(self):
        """Should return True when stock is synced."""
        mock_client = MagicMock()
        mock_client.exists.return_value = 1

        result = is_synced_today("000001.SZ", client=mock_client)

        assert result is True


class TestMarkSynced:
    """Tests for mark_synced function."""

    @patch("src.datahub.cache._get_today")
    def test_sets_key_with_expiration(self, mock_today):
        """Should set key with expiration."""
        mock_today.return_value = "20231201"
        mock_client = MagicMock()

        mark_synced("000001.SZ", client=mock_client)

        mock_client.setex.assert_called_once()
        call_args = mock_client.setex.call_args
        assert call_args[0][0] == "datahub:sync:20231201:000001.SZ"
        assert call_args[0][2] == "1"
        # Expiration should be positive
        assert call_args[0][1] > 0


class TestClearSyncCache:
    """Tests for clear_sync_cache function."""

    @patch("src.datahub.cache._get_today")
    def test_clears_today_cache_by_default(self, mock_today):
        """Should clear today's cache when no date provided."""
        mock_today.return_value = "20231201"
        mock_client = MagicMock()
        mock_client.scan_iter.return_value = iter(
            [
                "datahub:sync:20231201:000001.SZ",
                "datahub:sync:20231201:600000.SH",
            ]
        )
        mock_client.delete.return_value = 2

        result = clear_sync_cache(client=mock_client)

        assert result == 2
        mock_client.scan_iter.assert_called_with(match="datahub:sync:20231201:*")

    def test_clears_specific_date_cache(self):
        """Should clear cache for specific date."""
        mock_client = MagicMock()
        mock_client.scan_iter.return_value = iter(
            [
                "datahub:sync:20231115:000001.SZ",
            ]
        )
        mock_client.delete.return_value = 1

        result = clear_sync_cache(date="20231115", client=mock_client)

        assert result == 1
        mock_client.scan_iter.assert_called_with(match="datahub:sync:20231115:*")

    def test_returns_zero_when_no_keys(self):
        """Should return 0 when no keys to delete."""
        mock_client = MagicMock()
        mock_client.scan_iter.return_value = iter([])

        result = clear_sync_cache(date="20231201", client=mock_client)

        assert result == 0
        mock_client.delete.assert_not_called()


class TestGetSyncedCount:
    """Tests for get_synced_count function."""

    @patch("src.datahub.cache._get_today")
    def test_counts_today_by_default(self, mock_today):
        """Should count today's synced stocks by default."""
        mock_today.return_value = "20231201"
        mock_client = MagicMock()
        mock_client.scan_iter.return_value = iter(
            [
                "datahub:sync:20231201:000001.SZ",
                "datahub:sync:20231201:600000.SH",
                "datahub:sync:20231201:000002.SZ",
            ]
        )

        result = get_synced_count(client=mock_client)

        assert result == 3
        mock_client.scan_iter.assert_called_with(match="datahub:sync:20231201:*")

    def test_counts_specific_date(self):
        """Should count synced stocks for specific date."""
        mock_client = MagicMock()
        mock_client.scan_iter.return_value = iter(
            [
                "datahub:sync:20231115:000001.SZ",
            ]
        )

        result = get_synced_count(date="20231115", client=mock_client)

        assert result == 1

    def test_returns_zero_when_none_synced(self):
        """Should return 0 when no stocks synced."""
        mock_client = MagicMock()
        mock_client.scan_iter.return_value = iter([])

        result = get_synced_count(date="20231201", client=mock_client)

        assert result == 0


class TestRedisConnection:
    """Tests for Redis connection."""

    def test_redis_connection(self):
        """Test that we can connect to local Redis."""
        client = get_redis_client()
        try:
            result = client.ping()
            assert result is True
            print(f"\nRedis connection successful: {client.connection_pool.connection_kwargs}")
        except Exception as e:
            pytest.fail(f"Failed to connect to Redis: {e}")


@pytest.mark.integration
class TestRedisIntegration:
    """Integration tests that require a running Redis instance."""

    @pytest.fixture
    def redis_client(self):
        """Get Redis client for testing."""
        client = get_redis_client()
        try:
            client.ping()
        except Exception:
            pytest.skip("Redis not available")
        yield client
        # Cleanup test keys
        for key in client.scan_iter(match="datahub:sync:test*"):
            client.delete(key)

    def test_full_sync_workflow(self, redis_client):
        """Test full sync workflow with real Redis."""
        test_code = "TEST001.SZ"
        test_date = "test20231201"

        # Initially not synced
        key = f"datahub:sync:{test_date}:{test_code}"
        assert redis_client.exists(key) == 0

        # Mark as synced
        redis_client.setex(key, 3600, "1")

        # Now should be synced
        assert redis_client.exists(key) == 1

        # Cleanup
        redis_client.delete(key)
