"""Exact response and concurrent initialisation regression against source map."""
import concurrent.futures
import gzip
import json
import unittest
import wc_new_city_tiles as data

class TestNewCityLoadingCache(unittest.TestCase):
    def test_exact_cached_responses(self):
        for path in ('/api/wc-new-city/meta','/api/wc-new-city/tile/14/0/0',
                     '/api/wc-new-city/tile/14/-1/0','/api/wc-new-city/tile/11/0/0'):
            status,body,mime=data.route(path)
            self.assertEqual(status,200)
            raw,zipped,found_mime=data.encoded_json(path)
            self.assertEqual(found_mime,mime)
            self.assertEqual(raw,json.dumps(body,ensure_ascii=False,allow_nan=False,separators=(',',':')).encode())
            if zipped is not None:
                self.assertEqual(zipped,gzip.compress(raw,compresslevel=1,mtime=0))
                self.assertEqual(gzip.decompress(zipped),raw)
            self.assertIs(data.encoded_json(path)[0],raw)
        self.assertIsNone(data.encoded_json('/api/wc-new-city/tile/14/99/99'))
        self.assertIsNone(data.encoded_json('/api/wc-new-city/detail/1'))
        self.assertLessEqual(data._encoded_json.cache_info().currsize,25)
    def test_single_world(self):
        # Force a cold initialization even if another regression ran first.
        previous=data._world
        try:
            data._world=None
            with concurrent.futures.ThreadPoolExecutor(4) as pool:
                worlds=list(pool.map(lambda _:data.world(),range(4)))
            self.assertTrue(all(w is worlds[0] for w in worlds))
            self.assertEqual(len(worlds[0].layout['lots']),7314)
        finally:
            data._world=previous
            data._encoded_json.cache_clear()

if __name__=='__main__':unittest.main()
