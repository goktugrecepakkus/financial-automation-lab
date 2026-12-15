-- Independent arithmetic on document rows in original currency units and bank TRY kurus.
CREATE TEMP TABLE local_ok AS
SELECT b.id, b.payer, b.fee, b.net, s.original, b.fxrate,
       SUM((CASE WHEN l.amount<0 THEN -1 ELSE 1 END)*((abs(l.amount)*b.fxrate+5000)/10000)-((CASE WHEN l.amount<0 THEN -1 ELSE 1 END)*((abs(l.amount)*i.book+5000)/10000))) AS fx
FROM bank b JOIN slip s ON s.ref=b.ref JOIN line l ON l.ref=b.ref
LEFT JOIN invoice i ON i.id=l.invoice
WHERE b.ref IN (SELECT ref FROM bank GROUP BY ref HAVING COUNT(*)=1)
 AND b.id IN (SELECT id FROM bank GROUP BY id HAVING COUNT(*)=1)
 AND s.ref IN (SELECT ref FROM slip GROUP BY ref HAVING COUNT(*)=1)
GROUP BY b.id
HAVING COUNT(*)=COUNT(DISTINCT l.invoice)
 AND MIN(CASE WHEN i.id IS NOT NULL AND i.status='active' AND i.currency=b.currency
              AND i.party=b.payer AND s.party=b.payer AND i.face>0 AND i.book>0
              AND b.fee>=0 AND b.fxrate>0 AND (b.currency<>'TRY' OR b.fxrate=10000)
              AND ((l.amount>0 AND b.net>0 AND s.original IS NULL)
                OR (l.amount<0 AND b.net<0 AND s.original IS NOT NULL))
              THEN 1 ELSE 0 END)=1
 AND SUM((CASE WHEN l.amount<0 THEN -1 ELSE 1 END)*((abs(l.amount)*b.fxrate+5000)/10000))-b.fee=b.net;
CREATE INDEX local_id ON local_ok(id);
CREATE TEMP VIEW details AS
SELECT o.*, l.invoice, l.amount FROM local_ok o JOIN bank b ON b.id=o.id
JOIN line l ON l.ref=b.ref;
CREATE TEMP TABLE excess AS
SELECT d.invoice FROM details d JOIN invoice i ON i.id=d.invoice
WHERE d.net>0 GROUP BY d.invoice HAVING SUM(d.amount)>MAX(i.face);
CREATE UNIQUE INDEX excess_id ON excess(invoice);
CREATE TEMP TABLE sales AS
SELECT id FROM local_ok WHERE net>0
EXCEPT SELECT d.id FROM details d JOIN excess e ON e.invoice=d.invoice;
CREATE UNIQUE INDEX sale_id ON sales(id);
-- Require a confirmed positive original and the same invoice for every refund line.
CREATE TEMP TABLE refund_line AS
SELECT d.id,d.original,d.invoice,-d.amount AS returned,p.amount AS paid
FROM details d LEFT JOIN (SELECT x.* FROM details x JOIN sales s ON s.id=x.id) p
ON p.id=d.original AND p.invoice=d.invoice AND p.payer=d.payer
WHERE d.net<0;
CREATE TEMP TABLE bad_return AS
SELECT original,invoice FROM refund_line GROUP BY original,invoice
HAVING SUM(returned)>MAX(paid) OR COUNT(paid)<>COUNT(*);
CREATE INDEX bad_key ON bad_return(original,invoice);
SELECT id,fee,fx FROM local_ok WHERE id IN (SELECT id FROM sales)
OR (net<0 AND id NOT IN (SELECT r.id FROM refund_line r JOIN bad_return b
 ON r.original=b.original AND r.invoice=b.invoice));
