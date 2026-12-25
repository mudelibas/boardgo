import unittest
from unittest import mock

from updater.updater import check_for_update


def _fake_response(payload, status=200):
    r = mock.Mock()
    r.status_code = status
    r.json.return_value = payload
    r.raise_for_status.side_effect = None if status < 400 else Exception(f"HTTP {status}")
    return r


URL = "https://api.github.com/repos/owner/boardgo/releases/latest"


class GitHubReleaseTests(unittest.TestCase):
    def check(self, payload, current="0.1.0", status=200):
        with mock.patch("updater.updater.requests.get", return_value=_fake_response(payload, status)):
            return check_for_update(URL, current)

    def test_newer_github_release_is_reported(self):
        info = self.check({
            "tag_name": "v0.2.0",
            "html_url": "https://github.com/owner/boardgo/releases/tag/v0.2.0",
            "body": "Fixes",
        })
        self.assertEqual(info.version, "0.2.0")
        self.assertEqual(info.download_url, "https://github.com/owner/boardgo/releases/tag/v0.2.0")
        self.assertEqual(info.release_notes, "Fixes")

    def test_same_version_is_not_reported(self):
        self.assertIsNone(self.check({"tag_name": "v0.1.0", "html_url": "https://github.com/x"}))

    def test_legacy_json_format_still_works(self):
        info = self.check({"version": "1.0.0", "download_url": "https://example.com/dl"})
        self.assertEqual(info.version, "1.0.0")

    def test_non_https_download_url_is_rejected(self):
        self.assertIsNone(self.check({"tag_name": "v9.0.0", "html_url": "http://evil.example/x"}))
        self.assertIsNone(self.check({"version": "9.0.0", "download_url": "javascript:alert(1)"}))

    def test_http_error_raises(self):
        with self.assertRaises(Exception):
            self.check({"message": "Not Found"}, status=404)


if __name__ == "__main__":
    unittest.main()
