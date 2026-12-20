"""Measure round trips to an isolated PostgreSQL procedure and a local test API."""
from contextlib import contextmanager
from http.client import HTTPConnection
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
from pathlib import Path
import platform
import secrets
import socket
from statistics import median
from tempfile import TemporaryDirectory
from threading import Thread
from time import perf_counter

import pgserver
import psycopg

from brdocs import validate_many
from compare import samples
from reference import python_check


class Demo(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    disable_nagle_algorithm = True

    def log_message(self, *args):
        pass

    def do_POST(self):
        length = int(self.headers["Content-Length"])
        if self.path != "/check" or not 0 < length < 100000:
            self.send_error(400)
            return
        kind, values = json.loads(self.rfile.read(length))
        data = json.dumps([python_check(kind, x) for x in values]).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)


@contextmanager
def local_api():
    with HTTPServer(("127.0.0.1", 0), Demo) as server:
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        client = HTTPConnection(*server.server_address, timeout=10)

        def request(kind, docs):
            client.request("POST", "/check", json.dumps([kind, docs]).encode(),
                           {"Content-Type": "application/json"})
            response = client.getresponse()
            if response.status != 200:
                raise RuntimeError("Local API request failed")
            return json.loads(response.read())

        try:
            yield request
        finally:
            client.close()
            server.shutdown()
            thread.join()


@contextmanager
def database():
    # One disposable database, on loopback only, with a fresh password.
    with TemporaryDirectory() as tmp:
        directory = Path(tmp)
        data = directory / "pg"
        secret = secrets.token_urlsafe(32)
        password = directory / "password"
        password.write_text(secret + "\n")
        pgserver.initdb(["--no-locale", "--encoding=UTF8", "--username=experiment",
                         "--auth=scram-sha-256", f"--pwfile={password}"], pgdata=data)
        password.unlink()
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
        options = f'-h 127.0.0.1 -p {port} -k ""'
        pgserver.pg_ctl(["-w", "-l", str(directory / "pg.log"), "-o", options, "start"], pgdata=data)
        try:
            with psycopg.connect(host="127.0.0.1", port=port, dbname="postgres",
                                 user="experiment", password=secret) as connection:
                yield connection
        finally:
            pgserver.pg_ctl(["-m", "fast", "-w", "stop"], pgdata=data)


def main():
    with database() as conn, local_api() as api:
        conn.execute(Path(__file__).with_name("procedure.sql").read_text())

        def sql(kind, docs):
            return conn.execute("CALL pg_temp.validate_batch(%s, %s::text[], NULL)",
                                (kind, docs)).fetchone()[0]

        corpus = []
        for kind in ("cpf", "cnpj"):
            data, expected = samples(kind, 1_000, 20261220)
            values = [s.replace(".", "").replace("-", "").replace("/", "").upper() for s in data]
            corpus.append((kind, values, expected))

        def run(fn, batch):
            elapsed = 0
            for kind, docs, expected in corpus:
                start = perf_counter()
                actual = [flag for i in range(0, len(docs), batch) for flag in fn(kind, docs[i:i+batch])]
                elapsed += perf_counter() - start
                if actual != expected:
                    raise ValueError(f"Different decisions on {kind}")
            return elapsed

        results = {}
        for label, fn in [("procedure", sql), ("http", api), ("rattle_adapter", validate_many)]:
            # Repeating process startup for every record is intentionally costly.
            run(fn, 1000)
            timings = {1: [], 1000: []}
            for i in range(3):
                for size in ([1, 1000] if i % 2 == 0 else [1000, 1]):
                    timings[size].append(run(fn, size))
            results[label] = {size: dict(median_seconds=median(times), samples_seconds=times)
                              for size, times in timings.items()}
        print(json.dumps(dict(postgres=conn.execute("SHOW server_version").fetchone()[0],
                              python=platform.python_version(), rows=2000, results=results), indent=2))


if __name__ == "__main__":
    main()
