"""Typed bulk load through COPY into existing constrained DuckDB tables."""
import csv
import tempfile
from pathlib import Path

def copy_rows(con, relation, records):
    # relation is an internal constant, not external input.
    if not all(x.isidentifier() for x in relation.split(".")):
        raise ValueError("Invalid relation")
    sentinel="__FACTORYIQ_NULL__"
    with tempfile.TemporaryDirectory() as tmp:
        path=Path(tmp)/"rows.csv"
        with path.open("w",newline="",encoding="utf-8") as f:
            w=csv.writer(f)
            for record in records:
                if any(isinstance(v,str) and v==sentinel for v in record):
                    raise ValueError("Reserved null sentinel")
                w.writerow([sentinel if v is None else v for v in record])
        quoted=str(path.resolve()).replace("'","''")
        con.execute(f"COPY {relation} FROM '{quoted}' (FORMAT CSV, HEADER FALSE, NULL '{sentinel}')")
