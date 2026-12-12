from guardlib import *

LIMIT = 88
payload = "payload STRUCT<alpha INT64, beta STRING, gamma ARRAY<STRING>, delta STRUCT<eps INT64, zeta STRING, eta STRING>>"
long_col_min = "payload " + "struct<alpha int64, beta string, gamma array<string>, delta struct<eps int64, zeta string, eta string>>"
assert len("    " + long_col_min + ",") > LIMIT
long_opts = 'OPTIONS(description="' + "x" * 90 + '")'
src = ("CREATE TABLE t (col_a INT, " + payload + ", "
       "CONSTRAINT fk_orders_customer_region FOREIGN KEY (cust_id, reg_id) REFERENCES customers_master_table(cust_id, reg_id), "
       "CONSTRAINT uq_orders_customer_region_long_name UNIQUE (cust_id, reg_id, col_a)) PARTITION BY col_a " + long_opts + ";\n")
out = fmt(src)
lines = out.rstrip("\n").split("\n")
sq = [squash(l) for l in lines]
# the long column is not split (exempt from the limit)
if squash(long_col_min + ",") not in sq:
    fail("the column definition %r exceeds the limit in its minimal form and must stay on one line" % long_col_min[:60],
         "observed:\n" + out[:700])
if not any(l.startswith("options") and squash(l) == squash(long_opts.lower().replace("x" * 90, "x" * 90)) for l in lines):
    fail("the OPTIONS(...) post-body clause exceeds the limit in its minimal form and must stay on one line",
         "observed:\n" + out[:700])
for l in lines:
    f = l.strip().split(" ")[0]
    exempt = f in ("col_a", "payload") or l.startswith("options")
    if len(l) > LIMIT and not exempt:
        fail("line length limit is %d; this line has %d characters and is neither a column definition nor a post-body clause:" % (LIMIT, len(l)),
             l[:200], "input: a table whose CONSTRAINT lines are longer than the limit on one line")
sys.exit(0)
