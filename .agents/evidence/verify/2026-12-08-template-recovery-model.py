"""Design experiment with independent SQLite files for coordination and simulated provider receipts."""

import os
import sqlite3
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Barrier


def physical_write(directory, action, resource_id):
    """The experiment assumes the provider can commit an effect and its receipt together."""
    with sqlite3.connect(directory / "provider.db") as provider:
        if action == "create":
            provider.execute("INSERT INTO physical VALUES (?)", (resource_id,))
        else:
            changed = provider.execute("DELETE FROM physical WHERE id = ?", (resource_id,))
            assert changed.rowcount == 1
        provider.execute("INSERT INTO receipts VALUES (?, ?)", (action, resource_id))


def crash_after_write(directory, action, resource_id):
    child = subprocess.run([sys.executable, __file__, str(directory), action, resource_id], check=False)
    assert child.returncode == 73


def has_receipt(directory, action, resource_id):
    with sqlite3.connect(directory / "provider.db") as provider:
        return provider.execute(
            "SELECT 1 FROM receipts WHERE action = ? AND id = ?", (action, resource_id)
        ).fetchone() is not None


def inspect(catalog, physical_id):
    return catalog.execute(
        """SELECT name, phase FROM templates JOIN members USING (generation)
           WHERE members.id = ? AND phase != 'deleted'""",
        (physical_id,),
    ).fetchone()


def publish(catalog):
    return catalog.execute(
        """UPDATE templates SET published = 1 WHERE generation = 1 AND NOT EXISTS
           (SELECT 1 FROM members WHERE generation = 1 AND (id IS NULL OR step != 'done'))"""
    ).rowcount


def race_for_one_name(catalog_path):
    start = Barrier(2)

    def reserve(generation):
        with sqlite3.connect(catalog_path) as catalog:
            start.wait(timeout=5)
            try:
                catalog.execute("INSERT INTO templates VALUES (?, 'concurrent', 'creating', 0)", (generation,))
            except sqlite3.IntegrityError:
                return "conflict"
        return "reserved"

    with ThreadPoolExecutor(max_workers=2) as pool:
        assert sorted(pool.map(reserve, (10, 11))) == ["conflict", "reserved"]
    print("concurrent creates: one name reserved, one conflict")


def run(directory):
    catalog_path = directory / "catalog.db"
    with sqlite3.connect(directory / "provider.db") as provider:
        provider.executescript("""
            CREATE TABLE physical (id TEXT PRIMARY KEY);
            CREATE TABLE receipts (action TEXT, id TEXT, PRIMARY KEY (action, id));
        """)
    with sqlite3.connect(catalog_path) as catalog:
        catalog.executescript("""
            CREATE TABLE templates (generation INTEGER PRIMARY KEY, name TEXT, phase TEXT, published INTEGER);
            CREATE UNIQUE INDEX live_name ON templates(name) WHERE phase != 'deleted';
            CREATE TABLE members (generation INTEGER, cpu INTEGER, id TEXT UNIQUE, step TEXT,
                                  PRIMARY KEY (generation, cpu));
            INSERT INTO templates VALUES (1, 'reports', 'creating', 0);
        """)
        catalog.executemany(
            "INSERT INTO members VALUES (1, ?, NULL, 'pending')", [(1,), (2,), (4,), (8,)]
        )
        for cpu in (1, 2):
            resource_id = f"T{cpu}"
            physical_write(directory, "create", resource_id)
            catalog.execute("UPDATE members SET id = ?, step = 'done' WHERE cpu = ?", (resource_id, cpu))
        catalog.execute("UPDATE members SET step = 'dispatching' WHERE cpu = 4")

    crash_after_write(directory, "create", "T4")
    with sqlite3.connect(catalog_path) as catalog:
        assert publish(catalog) == 0
        assert inspect(catalog, "T4") is None
        assert catalog.execute("SELECT count(*) FROM templates WHERE published").fetchone() == (0,)
        catalog.execute("UPDATE members SET step = 'unknown' WHERE cpu = 4")
        assert publish(catalog) == 0
        # Recovery uses the original simulated receipt. It sends no second create for T4.
        assert has_receipt(directory, "create", "T4")
        catalog.execute("UPDATE members SET id = 'T4', step = 'done' WHERE cpu = 4")
        physical_write(directory, "create", "T8")
        catalog.execute("UPDATE members SET id = 'T8', step = 'done' WHERE cpu = 8")
    with sqlite3.connect(catalog_path) as catalog:
        assert publish(catalog) == 1
        catalog.rollback()
        assert catalog.execute("SELECT published FROM templates").fetchone() == (0,)
        assert publish(catalog) == 1
    print("create: no published partial template; recovered four distinct IDs")

    with sqlite3.connect(catalog_path) as catalog:
        catalog.execute("UPDATE templates SET phase = 'deleting' WHERE generation = 1")
        catalog.execute("UPDATE members SET step = 'pending' WHERE generation = 1")
    physical_write(directory, "delete", "T2")
    with sqlite3.connect(catalog_path) as catalog:
        catalog.execute("UPDATE members SET step = 'done' WHERE id = 'T2'")
        catalog.execute("UPDATE members SET step = 'failed' WHERE id = 'T4'")
    with sqlite3.connect(catalog_path) as catalog:
        for resource_id in ("T1", "T2", "T4", "T8"):
            assert inspect(catalog, resource_id) == ("reports", "deleting")
        progress = catalog.execute("SELECT id, step FROM members ORDER BY cpu").fetchall()
        assert progress == [("T1", "pending"), ("T2", "done"), ("T4", "failed"), ("T8", "pending")]
        print("during delete:", progress)
        try:
            catalog.execute("INSERT INTO templates VALUES (2, 'reports', 'creating', 0)")
        except sqlite3.IntegrityError:
            pass
        else:
            raise AssertionError("the old operation lost its name reservation")
        for resource_id in ("T4", "T8"):
            physical_write(directory, "delete", resource_id)
            catalog.execute("UPDATE members SET step = 'done' WHERE id = ?", (resource_id,))
        catalog.execute("UPDATE members SET step = 'dispatching' WHERE id = 'T1'")

    crash_after_write(directory, "delete", "T1")
    with sqlite3.connect(catalog_path) as catalog:
        assert inspect(catalog, "T2") == inspect(catalog, "T1") == ("reports", "deleting")
        assert has_receipt(directory, "delete", "T1")
        catalog.execute("UPDATE members SET step = 'done' WHERE id = 'T1'")
        result = catalog.execute(
            """UPDATE templates SET phase = 'deleted', published = 0 WHERE generation = 1
               AND NOT EXISTS (SELECT 1 FROM members WHERE generation = 1 AND step != 'done')"""
        )
        assert result.rowcount == 1
        catalog.execute("INSERT INTO templates VALUES (2, 'reports', 'creating', 0)")
        assert inspect(catalog, "T2") is None
    with sqlite3.connect(directory / "provider.db") as provider:
        assert provider.execute("SELECT count(*) FROM physical").fetchone() == (0,)
        assert provider.execute("SELECT count(*) FROM receipts").fetchone() == (8,)
    print("final delete: settled after restart; retired IDs do not resolve to the reused name")
    race_for_one_name(catalog_path)


if __name__ == "__main__":
    if len(sys.argv) == 4:
        physical_write(Path(sys.argv[1]), sys.argv[2], sys.argv[3])
        os._exit(73)  # Simulate a process that never acknowledges the committed provider write.
    with tempfile.TemporaryDirectory() as workdir:
        run(Path(workdir))
