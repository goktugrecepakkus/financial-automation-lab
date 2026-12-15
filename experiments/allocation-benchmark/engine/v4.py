"""Build proposals in Python; require a separate SQL eligibility and valuation check."""
from decimal import Decimal, ROUND_HALF_UP
import csv
import io
import json
import re
import sqlite3
import sys
import xml.etree.ElementTree as ET
from pathlib import Path


def read_items(doc):
    if doc["fmt"]=="json":
        rows=json.loads(doc["body"])
    elif doc["fmt"]=="csv":
        rows=list(csv.DictReader(io.StringIO(doc["body"]),delimiter=";"))
    elif doc["fmt"]=="xml":
        root=ET.fromstring(doc["body"])
        if root.tag!="payment" or any(n.tag!="item" for n in root):
            raise ValueError("unrecognized XML")
        rows=[n.attrib for n in root]
    else:
        raise ValueError("unknown format")
    result=[]
    for row in rows:
        a=row["amount"]
        if not re.fullmatch(r"-?[0-9]{1,12}",str(a)):
            raise ValueError("invalid minor units")
        result.append((row["invoice"],int(a)))
    return result


def quote(value):
    number=Decimal(str(value))
    scaled=number*10000
    if not number.is_finite() or scaled!=scaled.to_integral_value() or not 0<scaled<=10000000:
        raise ValueError("unsupported exchange rate")
    return int(scaled)


def value_in_kurus(amount,rate):
    result=Decimal(amount)*Decimal(str(rate))
    return int(result.quantize(Decimal(1),rounding=ROUND_HALF_UP))


def solve(src):
    db=sqlite3.connect(":memory:")
    db.executescript("""
    CREATE TABLE bank(id,ref,payer,net,fee,fxrate,currency);
    CREATE TABLE slip(ref,party,original);
    CREATE TABLE raw_invoice(id,party,face,book,currency,status,legal_no);
    CREATE TABLE line(ref,invoice,amount);
    """)
    def insert(table, fields, rows):
        db.executemany("INSERT INTO "+table+" VALUES ("+",".join("?" for _ in fields)+")",
                       (tuple(row[k] for k in fields) for row in rows))
    insert("bank","id ref payer net fee rate currency".split(),(dict(b,rate=quote(b["rate"])) for b in src["bank"]))
    insert("slip","ref party original".split(),src["slips"])
    insert("raw_invoice","id party face book currency status legal_no".split(),
           (dict(i,book=quote(i["book"]),legal_no=i.get("legal_no",i["id"])) for i in src["invoices"]))
    book={i["id"]:i["book"] for i in src["invoices"]}
    evidence={}
    for slip in src["slips"]:
        try:
            lines=read_items(slip)
        except (ValueError,KeyError,TypeError,ET.ParseError,csv.Error):
            continue
        ref=slip["ref"]
        evidence[ref]=lines
        db.executemany("INSERT INTO line VALUES (?,?,?)",((ref,i,a) for i,a in lines))
    db.executescript("""
    CREATE TABLE invoice AS SELECT * FROM raw_invoice WHERE id IN
      (SELECT id FROM raw_invoice GROUP BY id HAVING COUNT(*)=1)
      AND (party,legal_no) IN (SELECT party,legal_no FROM raw_invoice GROUP BY party,legal_no HAVING COUNT(*)=1);
    CREATE UNIQUE INDEX inv_id ON invoice(id);
    CREATE INDEX bank_ref ON bank(ref);
    CREATE INDEX bank_id ON bank(id);
    CREATE INDEX slip_ref ON slip(ref);
    CREATE INDEX line_ref ON line(ref);
    """)
    sql=Path(__file__).with_name("verify_v4.sql").read_text()
    setup,query=sql.rsplit("SELECT id,fee,fx",1)
    db.executescript(setup)
    verified={bid:(fee,fx) for bid,fee,fx in db.execute("SELECT id,fee,fx"+query)}
    db.close()
    out={}
    for b in src["bank"]:
        if b["id"] not in verified:
            continue
        lines=evidence[b["ref"]]
        gross=sum(value_in_kurus(a,b["rate"]) for _,a in lines)
        fee=gross-b["net"]
        fx=gross-sum(value_in_kurus(a,book[i]) for i,a in lines)
        if (fee,fx)==verified[b["id"]]:
            out[b["id"]]=dict(lines=sorted([i,a] for i,a in lines),fee=fee,fx=fx)
    return out


if __name__=="__main__":
    json.dump(solve(json.load(sys.stdin)),sys.stdout)
