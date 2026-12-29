from concurrent.futures import ThreadPoolExecutor, as_completed
import random
import time
from contextlib import contextmanager
from pytest import MonkeyPatch


@contextmanager
def timer(label):
    start = time.perf_counter()
    yield
    print(f'{label}: {time.perf_counter() - start:.2f} sec')


def fetch(url):
    time.sleep(random.uniform(0.1, 0.5))
    if random.random() < 0.1:
        raise ConnectionError(f"не удалось загрузить {url}")
    return len(url) * 100


def download_all(urls, max_workers):
    results = {}
    with ThreadPoolExecutor(max_workers=max_workers) as pool:
        futures = {pool.submit(fetch, url): url for url in urls}
        for future in as_completed(futures):
            url = futures[future]
            try:
                results[url] = future.result()
            except Exception as exc:
                results[url] = f"error: {exc}"
    return results


if __name__ == "__main__":
    urls = [f"https://example.com/page/{i}" for i in range(50)]
    for workers in (1, 5, 20, 50):
        with timer(f"max_workers={workers}"):
            download_all(urls, max_workers=workers)


    # тесты
    mp = MonkeyPatch()

    mp.setitem(globals(), "fetch", lambda url: 100)
    assert download_all(["x", "y"], 2) == {"x": 100, "y": 100}

    def fake_fetch(url):
        if url == "bad":
            raise ConnectionError("не удалось загрузить")
        return 200

    mp.setitem(globals(), "fetch", fake_fetch)
    assert download_all(["ok", "bad"], 2) == {"ok": 200, "bad": "error: не удалось загрузить"}

    urls = ["a", "b", "c"]
    assert set(download_all(urls, 2).keys()) == set(urls)