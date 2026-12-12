//! Guard scenarios for the wasmi coredump task (copied into crates/wasmi/tests/ by setup.sh, removed afterwards).
//! Every scenario writes into $GUARD_OUT:
//!   <name>.cd     the coredump bytes, if `coredump()` returned Some
//!   <name>.none   if `coredump()` returned None
//!   <name>.info   key=value lines (trap code, validity of the coredump as a Wasm module, ...)
//!   <name>.mem*   extra state captured at trap time
use std::{fmt::Write as _, path::PathBuf};
use wasmi::{Caller, Config, Engine, Error, Extern, Linker, Module, Store, Val};

fn out_dir() -> PathBuf {
    PathBuf::from(std::env::var("GUARD_OUT").expect("GUARD_OUT"))
}

fn engine(mode: u8) -> Engine {
    // mode 0: default config (generate_coredump never called)
    // mode 1: generate_coredump(true)
    // mode 2: generate_coredump(false)
    let mut config = Config::default();
    match mode {
        1 => {
            config.generate_coredump(true);
        }
        2 => {
            config.generate_coredump(false);
        }
        _ => {}
    }
    Engine::new(&config)
}

fn record(name: &str, err: &Error, extra: &str) {
    let dir = out_dir();
    let cd: Option<&[u8]> = err.coredump();
    let mut info = String::new();
    writeln!(info, "trap_code={:?}", err.as_trap_code()).unwrap();
    match cd {
        Some(bytes) => {
            std::fs::write(dir.join(format!("{name}.cd")), bytes).unwrap();
            let valid = match Module::new(&Engine::default(), bytes) {
                Ok(_) => "ok".to_string(),
                Err(e) => format!("{e}").replace('\n', " "),
            };
            writeln!(info, "module_new={valid}").unwrap();
        }
        None => {
            std::fs::write(dir.join(format!("{name}.none")), b"").unwrap();
        }
    }
    info.push_str(extra);
    std::fs::write(dir.join(format!("{name}.info")), info).unwrap();
}

const BASIC: &str = r#"
(module
  (memory (export "mem") 1)
  (func $u (export "unreachable") (param i32) unreachable)                      ;; func 0
  (func $d (export "div") (param i32) (result i32)                              ;; func 1
    (i32.div_s (i32.const 10) (local.get 0)))
  (func $o (export "oob") (param i32) (result i32)                              ;; func 2
    (i32.load (local.get 0)))
)"#;

fn basic(name: &str, mode: u8, which: &str) {
    let engine = engine(mode);
    let mut store = Store::new(&engine, ());
    let linker = <Linker<()>>::new(&engine);
    let module = Module::new(&engine, BASIC).unwrap();
    let instance = linker.instantiate_and_start(&mut store, &module).unwrap();
    let err = match which {
        // untyped Func::call
        "unreachable" => {
            let f = instance.get_func(&store, "unreachable").unwrap();
            f.call(&mut store, &[Val::I32(5)], &mut []).unwrap_err()
        }
        // TypedFunc::call
        "div" => {
            let f = instance.get_typed_func::<i32, i32>(&store, "div").unwrap();
            f.call(&mut store, 0).unwrap_err()
        }
        "oob" => {
            let f = instance.get_func(&store, "oob").unwrap();
            let mut res = [Val::I32(0)];
            f.call(&mut store, &[Val::I32(70000)], &mut res).unwrap_err()
        }
        _ => unreachable!(),
    };
    record(name, &err, "");
}

#[test]
fn s_unreachable_on() { basic("unreachable_on", 1, "unreachable"); }
#[test]
fn s_div_on() { basic("div_on", 1, "div"); }
#[test]
fn s_oob_on() { basic("oob_on", 1, "oob"); }
#[test]
fn s_unreachable_default() { basic("unreachable_default", 0, "unreachable"); }
#[test]
fn s_div_default() { basic("div_default", 0, "div"); }
#[test]
fn s_oob_default() { basic("oob_default", 0, "oob"); }
#[test]
fn s_unreachable_false() { basic("unreachable_false", 2, "unreachable"); }
#[test]
fn s_div_false() { basic("div_false", 2, "div"); }

const CHAIN: &str = r#"
(module
  (import "env" "nop" (func $nop))                                              ;; func 0
  (func $helper (result i32) (i32.const 7))                                     ;; func 1
  (func $leaf (param $p0 i32) (param $p1 i64)                                   ;; func 2
              (local $l0 f32) (local $l1 f64) (local $l2 i32)
    (local.set $l0 (f32.const -2.25))
    (local.set $l1 (f64.const 1234.5))
    (local.set $l2 (i32.const -1234567))
    (if (i32.eqz (local.get $p0)) (then (return)))
    unreachable)
  (func $mid (param $m0 i32) (local $m1 i64)                                    ;; func 3
    (local.set $m1 (i64.const 4294967301))
    (call $leaf (local.get $m0) (i64.const -9876543210123))
    (drop (local.get $m1)))
  (func $entry (export "chain") (param $e0 i32) (param $e1 i64)                 ;; func 4
    (call $mid (i32.add (local.get $e0) (i32.const 1))))
)"#;

#[test]
fn s_chain_on() {
    let engine = engine(1);
    let mut store = Store::new(&engine, ());
    let mut linker = <Linker<()>>::new(&engine);
    linker.func_wrap("env", "nop", || {}).unwrap();
    let module = Module::new(&engine, CHAIN).unwrap();
    let instance = linker.instantiate_and_start(&mut store, &module).unwrap();
    let f = instance.get_typed_func::<(i32, i64), ()>(&store, "chain").unwrap();
    let err = f.call(&mut store, (41, 77)).unwrap_err();
    record("chain_on", &err, "");
}

const REENTER: &str = r#"
(module
  (import "env" "reenter" (func $reenter (param i32)))                          ;; func 0 (host)
  (func $inner_leaf (param i32) (local i64)                                     ;; func 1
    (local.set 1 (i64.const 99))
    (if (i32.eqz (local.get 0)) (then (return)))
    unreachable)
  (func $inner (export "inner") (param i32)                                     ;; func 2
    (call $inner_leaf (i32.mul (local.get 0) (i32.const 2))))
  (func $outer (param i32)                                                      ;; func 3
    (call $reenter (i32.add (local.get 0) (i32.const 1))))
  (func $outer_entry (export "outer_entry") (param i32)                         ;; func 4
    (call $outer (local.get 0)))
)"#;

fn reenter(name: &str, mode: u8) {
    let engine = engine(mode);
    let mut store = Store::new(&engine, ());
    let mut linker = <Linker<()>>::new(&engine);
    linker
        .func_wrap(
            "env",
            "reenter",
            |mut caller: Caller<()>, x: i32| -> Result<(), Error> {
                let inner = caller
                    .get_export("inner")
                    .and_then(Extern::into_func)
                    .unwrap();
                inner.call(&mut caller, &[Val::I32(x)], &mut [])?;
                Ok(())
            },
        )
        .unwrap();
    let module = Module::new(&engine, REENTER).unwrap();
    let instance = linker.instantiate_and_start(&mut store, &module).unwrap();
    let f = instance.get_typed_func::<i32, ()>(&store, "outer_entry").unwrap();
    let err = f.call(&mut store, 10).unwrap_err();
    record(name, &err, "");
}

#[test]
fn s_reenter_on() { reenter("reenter_on", 1); }
#[test]
fn s_reenter_default() { reenter("reenter_default", 0); }

const HOSTERR: &str = r#"
(module
  (import "env" "fail" (func $fail (param i32)))
  (func $w (export "run") (param i32) (call $fail (local.get 0)))
)"#;

fn host_err(name: &str, exit: bool) {
    let engine = engine(1);
    let mut store = Store::new(&engine, ());
    let mut linker = <Linker<()>>::new(&engine);
    if exit {
        linker
            .func_wrap("env", "fail", |_c: Caller<()>, x: i32| -> Result<(), Error> {
                Err(Error::i32_exit(x))
            })
            .unwrap();
    } else {
        linker
            .func_wrap("env", "fail", |_c: Caller<()>, _x: i32| -> Result<(), Error> {
                Err(Error::new("guard host failure"))
            })
            .unwrap();
    }
    let module = Module::new(&engine, HOSTERR).unwrap();
    let instance = linker.instantiate_and_start(&mut store, &module).unwrap();
    let f = instance.get_typed_func::<i32, ()>(&store, "run").unwrap();
    let err = f.call(&mut store, 3).unwrap_err();
    record(name, &err, "");
}

#[test]
fn s_hosterr_on() { host_err("hosterr_on", false); }
#[test]
fn s_exit_on() { host_err("exit_on", true); }

const MEMGLOB: &str = r#"
(module
  (memory $m0 (export "mem0") 2 5)
  (memory $m1 (export "mem1") 1)
  (global $g0 (export "g0") (mut i32) (i32.const 1))
  (global $g1 (export "g1") (mut i64) (i64.const 2))
  (global $g2 (export "g2") f32 (f32.const 2.5))
  (global $g3 (export "g3") (mut f64) (f64.const 0))
  (data (memory $m0) (i32.const 16) "hello")
  (data (memory $m1) (i32.const 300) "world")
  (func (export "run") (param i32)                                              ;; func 0
    (i32.store $m0 (i32.const 100) (i32.const 0x11223344))
    (i64.store $m0 (i32.const 70000) (i64.const 0x0102030405060708))
    (i32.store8 $m0 (i32.const 131071) (i32.const 0xAB))
    (i32.store $m1 (i32.const 65532) (local.get 0))
    (global.set $g0 (i32.const -42))
    (global.set $g1 (i64.const 1099511627776))
    (global.set $g3 (f64.const 3.75))
    (if (i32.eqz (local.get 0)) (then (return)))
    unreachable)
)"#;

#[test]
fn s_memglob_on() {
    let engine = engine(1);
    let mut store = Store::new(&engine, ());
    let linker = <Linker<()>>::new(&engine);
    let module = Module::new(&engine, MEMGLOB).unwrap();
    let instance = linker.instantiate_and_start(&mut store, &module).unwrap();
    let f = instance.get_typed_func::<i32, ()>(&store, "run").unwrap();
    let err = f.call(&mut store, 0x55667788).unwrap_err();
    let dir = out_dir();
    for m in ["mem0", "mem1"] {
        let mem = instance.get_memory(&store, m).unwrap();
        std::fs::write(dir.join(format!("memglob_on.{m}")), mem.data(&store)).unwrap();
    }
    let mut extra = String::new();
    for g in ["g0", "g1", "g2", "g3"] {
        let v = instance.get_global(&store, g).unwrap().get(&store);
        let s = match v {
            Val::I32(x) => format!("i32:{x}"),
            Val::I64(x) => format!("i64:{x}"),
            Val::F32(x) => format!("f32:{}", f32::from(x)),
            Val::F64(x) => format!("f64:{}", f64::from(x)),
            _ => "other".to_string(),
        };
        writeln!(extra, "{g}={s}").unwrap();
    }
    record("memglob_on", &err, &extra);
}
