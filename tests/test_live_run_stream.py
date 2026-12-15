import os
import sys
import tempfile
import threading
import time
import unittest

BACKEND = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "backend")
if BACKEND not in sys.path:
    sys.path.insert(0, BACKEND)

import agent_live_run as lr  # noqa: E402

JPEG_A = b"\xff\xd8" + b"A" * 50 + b"\xff\xd9"
JPEG_B = b"\xff\xd8" + b"B" * 70 + b"\xff\xd9"


def frames(chunks):
    out = []
    for c in chunks:
        n = int.from_bytes(c[:4], "big")
        if n:
            out.append(c[4:4 + n])
    return out


class LiveRunStreamTests(unittest.TestCase):
    def test_sends_each_new_frame_and_ends_with_the_run(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "frame.jpg")
            with open(path, "wb") as fh:
                fh.write(JPEG_A)
            job = {"run_dir": d, "status": "running"}

            def later():
                time.sleep(0.3)
                with open(path, "wb") as fh:
                    fh.write(JPEG_B)
                os.utime(path, (time.time() + 5, time.time() + 5))
                time.sleep(0.3)
                job["status"] = "done"

            threading.Thread(target=later).start()
            got = frames(list(lr.frame_stream(job)))
            self.assertEqual(got, [JPEG_A, JPEG_B])

    def test_skips_a_half_written_frame(self):
        with tempfile.TemporaryDirectory() as d:
            with open(os.path.join(d, "frame.jpg"), "wb") as fh:
                fh.write(JPEG_A[:30])          # no end-of-image marker yet
            self.assertEqual(frames(list(lr.frame_stream({"run_dir": d, "status": "done"}))), [])


if __name__ == "__main__":
    unittest.main()
