from guardlib import *

src = ("create table t (id INT NOT NULL, age INT CHECK(age > 0), qty INT DEFAULT 0 NOT NULL, "
       "ref_id INT REFERENCES other_t(id), code CHAR(5) CONSTRAINT firstkey PRIMARY KEY, "
       "price INT CONSTRAINT price_ck CHECK(price > 0) NOT NULL, note TEXT NULL UNIQUE);\n")
body = ["id int not null,", "age int check (age > 0),", "qty int default 0 not null,",
        "ref_id int references other_t(id),", "code char(5) constraint firstkey primary key,",
        "price int constraint price_ck check (price > 0) not null,", "note text null unique"]
check_layout(src, "create table t (", body, [";"], "one-line-input")
src2 = ("create table t (\n  id INT NOT NULL,\n  age INT CHECK (age > 0),\n  code CHAR(5)\n    CONSTRAINT firstkey\n    PRIMARY KEY,\n"
        "  note TEXT DEFAULT 'N/A'\n);\n")
body2 = ["id int not null,", "age int check (age > 0),", "code char(5) constraint firstkey primary key,",
         "note text default 'N/A'"]
check_layout(src2, "create table t (", body2, [";"], "constraints-split-across-input-lines")
sys.exit(0)
