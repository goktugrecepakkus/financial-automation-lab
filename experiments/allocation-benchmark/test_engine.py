"""Regression cases adapted from the original benchmark's hand-authored cases."""
import json
import sys
import unittest
from copy import deepcopy
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "engine"))
from v4 import solve

def cases():
    def packet():
        return {"bank":[dict(id="b",ref="r",payer="c",net=90,fee=0,rate=1,currency="TRY")],
                "invoices":[dict(id="i",party="c",face=90,book=1,currency="TRY",status="active")],
                "slips":[dict(ref="r",party="c",original=None,fmt="json",body='[{"invoice":"i","amount":90}]')]}
    def result(lines,fee=0,fx=0):
        return dict(lines=lines,fee=fee,fx=fx)
    full={"b":result([["i",90]])}
    yield "plain",packet(),full
    p=packet(); p["bank"][0].update(net=85,fee=5)
    yield "fee",p,{"b":result([["i",90]],5)}
    p=packet(); p["slips"][0].update(fmt="xml",body='<payment><item invoice="i" amount="90"/></payment>')
    yield "xml",p,full
    p=packet(); p["bank"][0].update(currency="USD",rate=40,net=3600)
    p["invoices"][0].update(currency="USD",book=38)
    yield "fx",p,{"b":result([["i",90]],0,180)}
    p=packet(); p["invoices"][0]["face"]=160
    yield "partial",p,full
    p=packet(); p["bank"].append(dict(p["bank"][0],id="b2",ref="r2"))
    p["slips"].append(dict(p["slips"][0],ref="r2"))
    yield "two_claims_one_invoice",deepcopy(p),{}
    p["invoices"][0]["face"]=180
    yield "two_valid_partials",p,dict(full,b2=full["b"])
    p=packet(); p["bank"].append(dict(p["bank"][0],id="z",net=-90,ref="rz"))
    p["slips"].append(dict(p["slips"][0],ref="rz",original="b",body='[{"invoice":"i","amount":-90}]'))
    yield "refund",deepcopy(p),dict(full,z=result([["i",-90]]))
    p["slips"][1]["original"]="unknown"
    yield "orphan_refund",p,full
    p=packet(); p["slips"][0]["body"]='[{"invoice":"i","amount":89}]'
    yield "off_by_one",p,{}
    for name,table,field,value in [("cancel","invoices","status","cancelled"),("wrong","bank","payer","x"),
                                  ("currency","bank","currency","EUR")]:
        p=packet();p[table][0][field]=value
        yield name,p,{}
    p=packet();p["slips"]=[]
    yield "missing",p,{}
    p=packet();p["invoices"]*=2
    yield "duplicate",p,{}
    p=packet();p["invoices"][0]["legal_no"]="serial9"
    p["invoices"].append(dict(p["invoices"][0],id="i2"))
    yield "two_ids_one_legal_invoice",p,{}
    p=packet();p["invoices"][0].update(book="39.9950",currency="EUR",face=100)
    p["bank"][0].update(currency="EUR",rate="40.0050",fee=1,net=4000)
    p["slips"][0]["body"]='[{"invoice":"i","amount":100}]'
    yield "fx_half_up_fee",p,{"b":result([["i",100]],1,1)}
    p=packet();p["slips"][0]["body"]="unreadable"
    yield "bad_json",p,{}
    p=packet();p["slips"].append(dict(p["slips"][0]))
    yield "duplicate_remittance",p,{}

class RegressionTests(unittest.TestCase):
    def test_original_cases(self):
        for name,packet,expected in cases():
            with self.subTest(case=name):
                self.assertEqual(solve(packet),expected)

if __name__=="__main__":
    unittest.main(verbosity=2)
