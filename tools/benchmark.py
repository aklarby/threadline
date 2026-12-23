"""Exercise index, random seek, and export with synthetic messages only."""
import argparse
import json
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from threadline import demo, export
from threadline.database import Source

p = argparse.ArgumentParser()
p.add_argument("--count", type=int, default=100000)
n = p.parse_args().count
if n < 1000:
    p.error("Use at least 1000 messages.")

with tempfile.TemporaryDirectory() as d:
    path = Path(d)/"synthetic.db"
    demo.make(path, n)
    src = Source(path)
    with src.open() as r:
        chat = r.chats()[0]
        started = time.perf_counter()
        idx = r.index(1)
        assert len(idx)==n
        print(f"{n:,} rows, read index in {(time.perf_counter()-started)*1000:.1f} ms")
    for pos in (0,n//2,n-180):
        started = time.perf_counter()
        with src.open() as r:
            rows = r.batch(1,[mid for mid,_ in idx[pos:pos+180]])
            payload = json.dumps(rows)
            assert len(rows)==180 and rows[0]["id"]==idx[pos][0]
        print(f"Read and serialize 180 messages at {pos:,} in {(time.perf_counter()-started)*1000:.1f} ms")
    started = time.perf_counter()
    cursor, results = None, []
    while True:
        with src.open() as r:
            page = r.search("observatory", cursor)
        results.extend(page["hits"])
        cursor = page["before"]
        if cursor is None:
            break
    assert len(results) == len(demo.PEOPLE)
    assert {result["chat"] for result in results} == set(range(1,len(demo.PEOPLE)+1))
    assert results == sorted(results, key=lambda h: h["time"], reverse=True)
    print(f"Searched all {len(results)} threads in {(time.perf_counter()-started)*1000:.1f} ms")
    with src.open() as r, tempfile.TemporaryFile() as stream:
        started = time.perf_counter()
        export.write(r, [chat], "jsonl", stream)
        print(f"JSONL export in {time.perf_counter()-started:.2f} s")
        stream.seek(0)
        assert sum(1 for _ in stream)==n
        print(f"Verified all {n:,} lines.")
