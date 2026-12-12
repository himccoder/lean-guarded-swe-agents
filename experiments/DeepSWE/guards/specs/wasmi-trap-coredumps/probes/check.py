"""Checks for the wasmi coredump guard. Usage: python3 -I check.py <REQ> <out_dir>
Exit 0 = holds, 1 = violated (1-5 lines on stdout), 2 = could not evaluate."""
import os
import struct
import sys


class Bad(Exception):
    """A violation; the message is shown to the developer."""


REQ, OUT = sys.argv[1], sys.argv[2]

DESC = {
    "unreachable_on": "Func::call of an export that executes `unreachable` (func 0 of its module)",
    "div_on": "TypedFunc::call of an export doing i32.div_s by zero (func 1)",
    "oob_on": "Func::call of an export doing an out-of-bounds i32.load (func 2)",
    "chain_on": "trap in a call chain entry(func 4)->mid(func 3)->leaf(func 2), module imports 1 host func (func 0)",
    "reenter_on": "re-entrant trap: outer_entry(4)->outer(3)->host import(0)->inner(2)->inner_leaf(1) traps",
    "memglob_on": "trap after writing 2 memories and setting globals (func 0)",
    "name_on": "trap with coredump_executable_name(\"guard-exé\") set",
}
TRAPPING_ON = ["unreachable_on", "div_on", "oob_on", "chain_on", "reenter_on", "memglob_on"]


# ---------------------------------------------------------------- scenario outputs
def info(name):
    p = os.path.join(OUT, name + ".info")
    if not os.path.exists(p):
        log = os.path.join(os.path.dirname(OUT), f"run_s_{name}.log")
        msg = ""
        if os.path.exists(log):
            lines = open(log, errors="replace").read().splitlines()
            for i, l in enumerate(lines):
                if "panicked at" in l:
                    msg = " ".join(x.strip() for x in lines[i:i + 2])
                    break
            if not msg and lines:
                msg = lines[-1].strip()
        raise Bad(f"scenario '{DESC.get(name, name)}' did not complete: {msg[:300] or 'no output'}")
    d = {}
    for l in open(p, errors="replace").read().splitlines():
        if "=" in l:
            k, v = l.split("=", 1)
            d[k] = v
    return d


CUR = [None]


def coredump(name):
    CUR[0] = name
    i = info(name)
    p = os.path.join(OUT, name + ".cd")
    if not os.path.exists(p):
        raise Bad(f"with Config::generate_coredump(true), {DESC[name]}: the call failed with "
                  f"trap_code={i.get('trap_code')} but Error::coredump() returned None (expected Some(bytes))")
    return open(p, "rb").read(), i


# ---------------------------------------------------------------- binary parsing
def uleb(b, p, what):
    r = s = 0
    for _ in range(10):
        if p >= len(b):
            raise Bad(f"unexpected end of data while reading {what}")
        x = b[p]
        p += 1
        r |= (x & 0x7F) << s
        s += 7
        if not x & 0x80:
            return r, p
    raise Bad(f"unsigned LEB128 too long while reading {what}")


def u32(b, p, what):
    v, p = uleb(b, p, what)
    if v >= 1 << 32:
        raise Bad(f"{what} = {v} does not fit a u32")
    return v, p


def sleb(b, p, bits, what):
    r = s = 0
    while True:
        if p >= len(b):
            raise Bad(f"unexpected end of data while reading {what}")
        x = b[p]
        p += 1
        r |= (x & 0x7F) << s
        s += 7
        if not x & 0x80:
            break
        if s > bits + 7:
            raise Bad(f"signed LEB128 too long while reading {what}")
    if x & 0x40:
        r -= 1 << s
    r &= (1 << bits) - 1
    if r >= 1 << (bits - 1):
        r -= 1 << bits
    return r, p


def byte(b, p, what):
    if p >= len(b):
        raise Bad(f"unexpected end of data while reading {what}")
    return b[p], p + 1


def name_(b, p, what):
    n, p = u32(b, p, what + " length")
    if p + n > len(b):
        raise Bad(f"{what}: length {n} runs past the end of the section")
    try:
        s = b[p:p + n].decode("utf-8")
    except UnicodeDecodeError:
        raise Bad(f"{what} is not valid UTF-8: {b[p:p + n]!r}")
    return s, p + n


def zero(b, p, what):
    x, p = byte(b, p, what)
    if x != 0:
        raise Bad(f"{what}: expected leading byte 0x00, found 0x{x:02x}")
    return p


def value(b, p, what):
    t, p = byte(b, p, what + " tag")
    if t == 0x7F:
        v, p = sleb(b, p, 32, what)
        return ("i32", v), p
    if t == 0x7E:
        v, p = sleb(b, p, 64, what)
        return ("i64", v), p
    if t == 0x7D:
        if p + 4 > len(b):
            raise Bad(f"unexpected end of data in f32 {what}")
        return ("f32", struct.unpack("<f", b[p:p + 4])[0]), p + 4
    if t == 0x7C:
        if p + 8 > len(b):
            raise Bad(f"unexpected end of data in f64 {what}")
        return ("f64", struct.unpack("<d", b[p:p + 8])[0]), p + 8
    if t == 0x01:
        return ("missing", None), p
    raise Bad(f"{what}: unknown value tag 0x{t:02x} (expected 0x7F/0x7E/0x7D/0x7C/0x01)")


def done(b, p, what):
    if p != len(b):
        raise Bad(f"{what}: {len(b) - p} unexpected trailing byte(s) after the content the format defines")


def sections(b):
    if b[:8] != b"\x00asm\x01\x00\x00\x00":
        raise Bad(f"coredump does not start with the Wasm header 00 61 73 6d 01 00 00 00 (got {b[:8].hex(' ')})")
    p, out = 8, []
    while p < len(b):
        sid, p = byte(b, p, "section id")
        size, p = u32(b, p, f"size of section id {sid}")
        if p + size > len(b):
            raise Bad(f"section id {sid} declares size {size} which runs past the end of the coredump")
        out.append((sid, b[p:p + size]))
        p += size
    return out


def custom(b, nm):
    found = []
    for sid, pl in sections(b):
        if sid == 0:
            n, p = name_(pl, 0, "custom section name")
            if n == nm:
                found.append(pl[p:])
    if not found:
        raise Bad(f"coredump has no \"{nm}\" custom section")
    if len(found) > 1:
        raise Bad(f"coredump has {len(found)} \"{nm}\" custom sections (expected one)")
    return found[0]


def parse_core(b):
    pl = custom(b, "core")
    p = zero(pl, 0, '"core" section')
    n, p = name_(pl, p, "executable name")
    done(pl, p, '"core" section')
    return n


def parse_modules(b):
    pl = custom(b, "coremodules")
    cnt, p = u32(pl, 0, "coremodules count")
    mods = []
    for i in range(cnt):
        p = zero(pl, p, f"coremodules entry {i}")
        n, p = name_(pl, p, f"coremodules entry {i} module name")
        mods.append(n)
    done(pl, p, '"coremodules" section')
    return mods


def parse_instances(b):
    pl = custom(b, "coreinstances")
    cnt, p = u32(pl, 0, "coreinstances count")
    insts = []
    for i in range(cnt):
        p = zero(pl, p, f"coreinstances entry {i}")
        m, p = u32(pl, p, f"coreinstances entry {i} module index")
        lists = []
        for kind in ("memory", "global"):
            k, p = u32(pl, p, f"coreinstances entry {i} {kind} count")
            xs = []
            for j in range(k):
                x, p = u32(pl, p, f"coreinstances entry {i} {kind} index {j}")
                xs.append(x)
            lists.append(xs)
        insts.append((m, lists[0], lists[1]))
    done(pl, p, '"coreinstances" section')
    return insts


def parse_stack(b):
    pl = custom(b, "corestack")
    p = zero(pl, 0, '"corestack" section')
    thread, p = name_(pl, p, "corestack thread name")
    cnt, p = u32(pl, p, "corestack frame count")
    frames = []
    for i in range(cnt):
        p = zero(pl, p, f"frame {i}")
        inst, p = u32(pl, p, f"frame {i} instance index")
        func, p = u32(pl, p, f"frame {i} function index")
        off, p = u32(pl, p, f"frame {i} code offset")
        vals = []
        for kind in ("locals", "operand stack"):
            k, p = u32(pl, p, f"frame {i} {kind} count")
            xs = []
            for j in range(k):
                v, p = value(pl, p, f"frame {i} {kind} value {j}")
                xs.append(v)
            vals.append(xs)
        frames.append({"inst": inst, "func": func, "off": off, "locals": vals[0], "stack": vals[1]})
    done(pl, p, '"corestack" section')
    return thread, frames


def std_section(b, sid):
    xs = [pl for s, pl in sections(b) if s == sid]
    if len(xs) > 1:
        raise Bad(f"coredump has {len(xs)} sections with id {sid} (expected at most one)")
    return xs[0] if xs else None


def parse_memories(b):
    pl = std_section(b, 5)
    if pl is None:
        return []
    cnt, p = u32(pl, 0, "memory count")
    mems = []
    for i in range(cnt):
        flags, p = byte(pl, p, f"memory {i} flags")
        rd = uleb if flags & 0x04 else u32
        mn, p = rd(pl, p, f"memory {i} initial page count")
        mx = None
        if flags & 0x01:
            mx, p = rd(pl, p, f"memory {i} maximum")
        if flags & 0x08:
            _, p = u32(pl, p, f"memory {i} page size")
        mems.append((flags, mn, mx))
    done(pl, p, "memory section (id 5)")
    return mems


def init_expr(pl, p, what):
    op, p = byte(pl, p, what + " opcode")
    if op == 0x41:
        v, p = sleb(pl, p, 32, what)
        v = ("i32", v)
    elif op == 0x42:
        v, p = sleb(pl, p, 64, what)
        v = ("i64", v)
    elif op == 0x43:
        v, p = ("f32", struct.unpack("<f", pl[p:p + 4])[0]), p + 4
    elif op == 0x44:
        v, p = ("f64", struct.unpack("<d", pl[p:p + 8])[0]), p + 8
    else:
        raise Bad(f"{what}: unsupported init opcode 0x{op:02x} (expected i32/i64/f32/f64.const)")
    end, p = byte(pl, p, what + " end")
    if end != 0x0B:
        raise Bad(f"{what}: expected end opcode 0x0B after the constant, found 0x{end:02x}")
    return v, p


def parse_globals(b):
    pl = std_section(b, 6)
    if pl is None:
        return []
    cnt, p = u32(pl, 0, "global count")
    gs = []
    for i in range(cnt):
        vt, p = byte(pl, p, f"global {i} valtype")
        mu, p = byte(pl, p, f"global {i} mutability")
        v, p = init_expr(pl, p, f"global {i} init expression")
        gs.append((vt, mu, v))
    done(pl, p, "global section (id 6)")
    return gs


def parse_data(b):
    pl = std_section(b, 11)
    if pl is None:
        return []
    cnt, p = u32(pl, 0, "data segment count")
    segs = []
    for i in range(cnt):
        flags, p = u32(pl, p, f"data segment {i} flags")
        if flags == 0:
            mem = 0
        elif flags == 2:
            mem, p = u32(pl, p, f"data segment {i} memory index")
        else:
            raise Bad(f"data segment {i}: flags {flags}; expected an active segment (0, or 2 + memory index)")
        (t, off), p = init_expr(pl, p, f"data segment {i} offset expression")
        if t == "i32":
            off &= 0xFFFFFFFF
        elif t != "i64":
            raise Bad(f"data segment {i}: offset expression is {t}.const, expected i32.const")
        n, p = u32(pl, p, f"data segment {i} byte count")
        if p + n > len(pl):
            raise Bad(f"data segment {i}: {n} bytes run past the end of the data section")
        segs.append((mem, off, pl[p:p + n]))
        p += n
    done(pl, p, "data section (id 11)")
    return segs


def fmt_g(g):
    return None if g is None else f"(0x{g[0]:02x}, {g[1]}, {g[2][0]}.const {g[2][1]})"


def fmt_frames(frames):
    return "[" + ", ".join(str(f["func"]) for f in frames) + "]"


def fmt_val(v):
    return "unrecoverable(0x01)" if v[0] == "missing" else f"{v[0]} {v[1]}"


# ---------------------------------------------------------------- requirement checks
def r1():
    for s in TRAPPING_ON:
        b, _ = coredump(s)
        if len(b) == 0:
            raise Bad(f"with generate_coredump(true), {DESC[s]}: Error::coredump() returned Some(empty slice)")


def r2():
    for s, how in [("unreachable_default", "default Config"), ("div_default", "default Config"),
                   ("oob_default", "default Config"), ("reenter_default", "default Config"),
                   ("unreachable_false", "generate_coredump(false)"), ("div_false", "generate_coredump(false)")]:
        i = info(s)
        if not os.path.exists(os.path.join(OUT, s + ".none")):
            n = os.path.getsize(os.path.join(OUT, s + ".cd"))
            raise Bad(f"with {how} (coredumps not enabled), {DESC[s.rsplit('_', 1)[0] + '_on']}: "
                      f"Error::coredump() returned Some({n} bytes); expected None because coredumps are opt-in")


def r_hosterr():
    for s, what in [("hosterr_on", "Err(wasmi::Error::new(\"guard host failure\"))"),
                    ("exit_on", "Err(wasmi::Error::i32_exit(3))")]:
        info(s)
        if not os.path.exists(os.path.join(OUT, s + ".none")):
            n = os.path.getsize(os.path.join(OUT, s + ".cd"))
            raise Bad(f"with generate_coredump(true), a host function called from Wasm returned {what}; "
                      f"Error::coredump() returned Some({n} bytes) but coredumps are only generated for Wasm traps "
                      f"(expected None)")


def r3():
    for s in TRAPPING_ON:
        b, i = coredump(s)
        sections(b)
        if i.get("module_new") != "ok":
            raise Bad(f"coredump of scenario '{DESC[s]}' is not a valid Wasm binary: "
                      f"wasmi::Module::new(&Engine::default(), coredump) failed: {i.get('module_new', '?')[:250]}")


def r4():
    b, _ = coredump("unreachable_on")
    n = parse_core(b)
    if n != "":
        raise Bad(f"coredump_executable_name was never called, so the \"core\" section should hold the empty name "
                  f"(payload 00 00), but it holds executable name {n!r}")


def r5():
    b, _ = coredump("name_on")
    n = parse_core(b)
    if n != "guard-exé":
        raise Bad(f"after Config::coredump_executable_name(\"guard-exé\"), the \"core\" section holds executable "
                  f"name {n!r}; expected \"guard-exé\" (LEB128 byte length 10, UTF-8)")


def r6():
    for s in TRAPPING_ON:
        b, _ = coredump(s)
        mods = parse_modules(b)
        if not mods:
            raise Bad(f"scenario '{DESC[s]}': \"coremodules\" lists 0 modules; the trapping module must be listed")


def r7():
    for s in TRAPPING_ON:
        b, _ = coredump(s)
        mods = parse_modules(b)
        nm = len(mods)
        if not mods:
            raise Bad(f"scenario '{DESC[s]}': \"coremodules\" lists 0 modules; the trapping module must be listed")
        insts = parse_instances(b)
        nmem, ng = len(parse_memories(b)), len(parse_globals(b))
        if not insts:
            raise Bad(f"scenario '{DESC[s]}': \"coreinstances\" lists 0 instances")
        for k, (m, mems, gs) in enumerate(insts):
            if m >= nm:
                raise Bad(f"scenario '{DESC[s]}': coreinstances entry {k} has module index {m} but "
                          f"\"coremodules\" lists only {nm} module(s)")
            for x in mems:
                if x >= nmem:
                    raise Bad(f"scenario '{DESC[s]}': coreinstances entry {k} lists memory index {x} but the "
                              f"coredump's memory section (id 5) defines only {nmem} memories")
            for x in gs:
                if x >= ng:
                    raise Bad(f"scenario '{DESC[s]}': coreinstances entry {k} lists global index {x} but the "
                              f"coredump's global section (id 6) defines only {ng} globals")


def r8():
    for s in TRAPPING_ON:
        b, _ = coredump(s)
        ni = len(parse_instances(b))
        _, frames = parse_stack(b)
        if not frames:
            raise Bad(f"scenario '{DESC[s]}': \"corestack\" has 0 frames; expected the trapping Wasm frames")
        for k, f in enumerate(frames):
            if f["inst"] >= ni:
                raise Bad(f"scenario '{DESC[s]}': corestack frame {k} has instance index {f['inst']} but "
                          f"\"coreinstances\" lists only {ni} instance(s)")


EXPECT_FUNCS = {"unreachable_on": [0], "div_on": [1], "oob_on": [2], "chain_on": [2, 3, 4], "memglob_on": [0]}


def r9():
    for s, want in EXPECT_FUNCS.items():
        b, _ = coredump(s)
        _, frames = parse_stack(b)
        got = [f["func"] for f in frames]
        if got != want:
            raise Bad(f"scenario '{DESC[s]}': corestack function indices (youngest first) are {got}; expected "
                      f"{want} (trap site first, entry last; indices in the module's function index space, "
                      f"imported functions included)")
        if len({f["inst"] for f in frames}) != 1:
            raise Bad(f"scenario '{DESC[s]}': frames of one instance carry different instance indices "
                      f"{[f['inst'] for f in frames]}")


EXPECT_LOCALS = {
    "unreachable_on": {0: [("i32", 5)]},
    "div_on": {1: [("i32", 0)]},
    "oob_on": {2: [("i32", 70000)]},
    "memglob_on": {0: [("i32", 0x55667788)]},
    "chain_on": {2: [("i32", 42), ("i64", -9876543210123), ("f32", -2.25), ("f64", 1234.5), ("i32", -1234567)],
                 3: [("i32", 42), ("i64", 4294967301)],
                 4: [("i32", 41), ("i64", 77)]},
    "reenter_on": {1: [("i32", 22), ("i64", 99)], 2: [("i32", 11)], 3: [("i32", 10)], 4: [("i32", 10)]},
}


def r10():
    for s, per_func in EXPECT_LOCALS.items():
        b, _ = coredump(s)
        _, frames = parse_stack(b)
        matched = 0
        for func, want in per_func.items():
            fr = [f for f in frames if f["func"] == func]
            if not fr:
                continue
            matched += 1
            got = fr[0]["locals"]
            if got != want:
                raise Bad(f"scenario '{DESC[s]}': frame of func {func} has locals "
                          f"[{', '.join(fmt_val(v) for v in got)}]; expected "
                          f"[{', '.join(fmt_val(v) for v in want)}] (params then declared locals, each tagged "
                          f"by its declared type with its value at trap time)")
        if not matched:
            raise Bad(f"scenario '{DESC[s]}': no corestack frame has any of the function indices "
                      f"{sorted(per_func)} (frames: {fmt_frames(frames)}), so locals could not be compared")


def r11():
    b, _ = coredump("reenter_on")
    _, frames = parse_stack(b)
    got = [f["func"] for f in frames]
    if got != [1, 2, 3, 4]:
        hint = ""
        if got[:2] == [1, 2] and 3 not in got:
            hint = " (frames of the outer Wasm execution are missing)"
        elif 0 in got:
            hint = " (func 0 is the host import; host frames must be excluded)"
        elif got[:1] != [1]:
            hint = " (frames of the inner execution that trapped are missing or misordered)"
        raise Bad(f"scenario '{DESC['reenter_on']}': corestack function indices (youngest first) are {got}; "
                  f"expected [1, 2, 3, 4]{hint}")


def trap_instance(s):
    b, _ = coredump(s)
    insts = parse_instances(b)
    _, frames = parse_stack(b)
    if not frames or frames[0]["inst"] >= len(insts):
        raise Bad(f"scenario '{DESC[s]}': cannot find the trapping instance (youngest corestack frame's "
                  f"instance index must refer to a \"coreinstances\" entry)")
    return b, insts[frames[0]["inst"]]


def r12():
    for s, want in [("memglob_on", [(0x01, 2, 5), (0x00, 1, None)]), ("unreachable_on", [(0x00, 1, None)])]:
        b, (_, mems, _) = trap_instance(s)
        sec = parse_memories(b)
        if len(mems) != len(want):
            raise Bad(f"scenario '{DESC[s]}': the trapping instance has {len(want)} memories but its "
                      f"coreinstances entry lists {len(mems)} memory indices {mems}")
        for k, (x, w) in enumerate(zip(mems, want)):
            got = sec[x] if x < len(sec) else None
            if got != w:
                raise Bad(f"scenario '{DESC[s]}': instance memory {k} maps to coredump memory {x} whose type "
                          f"(flags, initial pages, max) is {got}; expected {w}")


def r13():
    b, (_, mems, _) = trap_instance("memglob_on")
    segs = parse_data(b)
    if len(mems) != 2:
        raise Bad(f"scenario '{DESC['memglob_on']}': coreinstances entry lists {len(mems)} memories, expected 2")
    for k, x in enumerate(mems):
        actual = open(os.path.join(OUT, f"memglob_on.mem{k}"), "rb").read()
        img = bytearray(len(actual))
        for (m, off, data) in segs:
            if m != x:
                continue
            if off + len(data) > len(img):
                raise Bad(f"data segment for coredump memory {x} at offset {off} with {len(data)} bytes exceeds "
                          f"the memory's size at trap time ({len(img)} bytes)")
            img[off:off + len(data)] = data
        if bytes(img) != actual:
            i = next(j for j in range(len(img)) if img[j] != actual[j])
            raise Bad(f"scenario '{DESC['memglob_on']}': memory {k} (coredump memory {x}) rebuilt from the data "
                      f"section differs from its contents at trap time at byte {i}: coredump has 0x{img[i]:02x}, "
                      f"memory had 0x{actual[i]:02x}")


def r14():
    b, (_, _, gidx) = trap_instance("memglob_on")
    sec = parse_globals(b)
    want = [(0x7F, 1, ("i32", -42)), (0x7E, 1, ("i64", 1099511627776)), (0x7D, 0, ("f32", 2.5)),
            (0x7C, 1, ("f64", 3.75))]
    if len(gidx) != 4:
        raise Bad(f"scenario '{DESC['memglob_on']}': the module defines 4 globals but its coreinstances entry "
                  f"lists {len(gidx)} global indices {gidx}")
    for k, (x, w) in enumerate(zip(gidx, want)):
        got = sec[x] if x < len(sec) else None
        if got != w:
            raise Bad(f"scenario '{DESC['memglob_on']}': instance global {k} maps to coredump global {x} = "
                      f"(valtype, mutability, init value) {fmt_g(got)}; expected {fmt_g(w)} (value at trap time)")


def r15():
    for on, off in [("unreachable_on", "unreachable_default"), ("div_on", "div_default"),
                    ("oob_on", "oob_default"), ("reenter_on", "reenter_default")]:
        a, c = info(on).get("trap_code"), info(off).get("trap_code")
        if a != c:
            raise Bad(f"{DESC[on]}: Error::as_trap_code() is {a} with generate_coredump(true) but {c} without; "
                      f"enabling coredumps must not change which error/trap is reported")


# requirement id (spec.json) -> check
CHECKS = {"R1": r1, "R2": r2, "R3": r_hosterr, "R4": r3, "R5": r4, "R6": r5, "R8": r7, "R9": r8,
          "R10": r9, "R11": r10, "R12": r11, "R14": r12, "R15": r14, "R16": r13, "R17": r15}

if __name__ == "__main__":
    try:
        CHECKS[REQ]()
    except Bad as e:
        msg = str(e)
        if CUR[0] and "scenario" not in msg and "coredump_executable_name" not in msg:
            msg = f"coredump of scenario '{DESC.get(CUR[0], CUR[0])}': {msg}"
        print(msg[:900])
        sys.exit(1)
    except Exception as e:  # noqa: BLE001
        print(f"guard checker error: {type(e).__name__}: {e}")
        sys.exit(2)
    sys.exit(0)
