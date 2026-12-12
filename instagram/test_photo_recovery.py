"""COR15 offline transport and integrity tests. No network, publication or real waits."""
import hashlib
import io
import unittest
from email.utils import formatdate
from unittest.mock import patch

from PIL import Image
import requests
import render_social as renderer


class PhotoRecovery(unittest.TestCase):
    slide = {'asset_type': 'press_photo', 'image_url': 'https://example.org/unique.jpg'}

    @classmethod
    def setUpClass(cls):
        buf = io.BytesIO()
        Image.effect_noise((780, 900), 85).convert('RGB').save(buf, 'JPEG', quality=88)
        cls.jpeg = buf.getvalue()

    def setUp(self):
        self.clock = 0
        self.waits = []
        self.patch(renderer, 'NEXT_FETCH_EARLIEST', 0)
        self.patch(renderer, 'PHOTO_CACHE', {})
        self.patch(renderer, 'PHOTO_RETRIES_LEFT', 4)
        self.patch(renderer, 'PHOTO_RETRY_SECONDS_LEFT', 180)
        clock = self.patch(renderer, 'time')
        clock.monotonic.side_effect = lambda: self.clock
        clock.sleep.side_effect = self.wait
        clock.time.return_value = 1770000000
        self.get = self.patch(renderer.requests, 'get')

    def patch(self, *args):
        p = patch.object(*args)
        self.addCleanup(p.stop)
        return p.start()

    def wait(self, seconds):
        self.waits.append(seconds)
        self.clock += seconds

    def response(self, code=200, retry=None):
        r = requests.Response()
        r.url = self.slide['image_url']
        r.status_code = code
        r.headers['Content-Type'] = 'image/jpeg'
        r._content = self.jpeg
        r._content_consumed = True
        if retry is not None:
            r.headers['Retry-After'] = retry
        return r

    def photo(self):
        return renderer.fetch_photo(self.slide)

    def test_timeout_recovery_exact_source_bytes_and_cache(self):
        self.get.side_effect = [requests.Timeout(), self.response(503), self.response()]
        img = self.photo()
        self.assertEqual(img.info['entressala_source_sha256'], hashlib.sha256(self.jpeg).hexdigest())
        self.assertEqual(self.photo().tobytes(), img.tobytes())
        self.assertEqual(self.waits, [30, 60])
        self.assertEqual([c.args[0] for c in self.get.call_args_list], [self.slide['image_url']] * 3)

    def test_partial_connection_and_reset(self):
        self.get.side_effect = [requests.exceptions.ChunkedEncodingError(),
                                requests.ConnectionError('Connection reset'), self.response()]
        self.photo()
        self.assertEqual(self.get.call_count, 3)

    def test_supported_http_errors(self):
        for code in (408, 429, 500, 502, 503, 504):
            with self.subTest(status=code):
                self.get.reset_mock()
                self.get.side_effect = [self.response(code, '7'), self.response()]
                with patch.object(renderer, 'PHOTO_RETRIES_LEFT', 1):
                    self.assertEqual(renderer._download_photo(self.slide['image_url']).status_code, 200)
                self.assertEqual(self.get.call_count, 2)

    def test_retry_after_seconds_date_and_floor(self):
        self.get.side_effect = [self.response(429, '0'), self.response(503, '25'),
                                self.response(429, formatdate(1770000039, usegmt=True)), self.response()]
        self.photo()
        self.assertEqual(self.waits, [7, 25, 39])

    def test_no_early_retry_for_long_or_invalid_header(self):
        for hint in ('181', '-1', 'no', formatdate(1770000200, usegmt=True)):
            with self.subTest(hint=hint):
                self.get.reset_mock()
                self.get.return_value = self.response(429, hint)
                with self.assertRaises(RuntimeError):
                    self.photo()
                self.assertEqual(self.get.call_count, 1)
        self.assertEqual(renderer.PHOTO_RETRIES_LEFT, 4)

    def test_exhaustion_has_no_final_sleep_and_no_cache(self):
        self.get.side_effect = [self.response(504) for _ in range(4)]
        with self.assertRaisesRegex(RuntimeError, 'exhausted'):
            self.photo()
        self.assertEqual(self.waits, [30, 60, 90])
        self.assertFalse(renderer.PHOTO_CACHE)
        self.assertEqual(self.get.call_count, 4)

    def test_limits_shared_between_photos(self):
        self.get.side_effect = [self.response(code, '10') for code in
                                (429, 429, 200, 429, 429, 200, 429)]
        for i in (1, 2):
            renderer.fetch_photo(dict(self.slide, image_url=f'https://example.org/{i}.jpg'))
        with self.assertRaisesRegex(RuntimeError, 'exhausted'):
            self.photo()
        self.assertEqual(self.get.call_count, 7)
        self.assertEqual(self.waits, [10, 10, 7, 10, 10, 7])

    def test_wait_budget_shared_across_requests(self):
        self.get.side_effect = [self.response(429, '150'), self.response(), self.response(503, '31')]
        renderer.fetch_photo(dict(self.slide, image_url='https://example.org/other.jpg'))
        with self.assertRaisesRegex(RuntimeError, 'budget'):
            self.photo()
        self.assertEqual(self.get.call_count, 3)
        self.assertEqual(self.waits, [150, 7])

    def test_denied_and_missing_are_terminal(self):
        for code in (400, 401, 403, 404, 410, 451):
            self.get.reset_mock()
            self.get.return_value = self.response(code)
            with self.assertRaises(requests.HTTPError):
                self.photo()
            self.assertEqual(self.get.call_count, 1)
        self.assertEqual(renderer.PHOTO_RETRIES_LEFT, 4)

    def test_tls_proxy_and_unknown_errors_are_terminal(self):
        for error in (requests.exceptions.SSLError('connection reset'),
                      requests.exceptions.ProxyError('connection reset'),
                      requests.ConnectionError('unknown'), requests.TooManyRedirects()):
            self.get.reset_mock()
            self.get.side_effect = error
            with self.assertRaises(type(error)):
                self.photo()
            self.assertEqual(self.get.call_count, 1)

    def test_recovery_preserves_image_checks(self):
        html, tiny, insecure = self.response(), self.response(), self.response()
        html.headers['Content-Type'] = 'text/html'
        tiny._content = b'not a photo'
        insecure.url = 'http://example.org/image.jpg'
        for bad in (html, tiny, insecure):
            self.get.reset_mock()
            self.get.side_effect = [requests.Timeout(), bad]
            with self.assertRaises(ValueError):
                self.photo()
            self.assertEqual(self.get.call_count, 2)
            self.assertFalse(renderer.PHOTO_CACHE)
