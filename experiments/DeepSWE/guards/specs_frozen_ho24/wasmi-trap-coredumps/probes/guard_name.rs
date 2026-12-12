//! Guard scenario: custom executable name (copied into crates/wasmi/tests/ by setup.sh, removed afterwards).
//! __NAME_ARG__ is replaced by setup.sh with a &str literal, or with String::from(..) as a fallback.
use std::path::PathBuf;
use wasmi::{Config, Engine, Linker, Module, Store, Val};

#[test]
fn s_name_on() {
    let dir = PathBuf::from(std::env::var("GUARD_OUT").expect("GUARD_OUT"));
    let mut config = Config::default();
    config.coredump_executable_name(__NAME_ARG__);
    config.generate_coredump(true);
    let engine = Engine::new(&config);
    let mut store = Store::new(&engine, ());
    let linker = <Linker<()>>::new(&engine);
    let module = Module::new(&engine, r#"(module (func (export "u") (param i32) unreachable))"#).unwrap();
    let instance = linker.instantiate_and_start(&mut store, &module).unwrap();
    let f = instance.get_func(&store, "u").unwrap();
    let err = f.call(&mut store, &[Val::I32(1)], &mut []).unwrap_err();
    let cd: Option<&[u8]> = err.coredump();
    match cd {
        Some(bytes) => std::fs::write(dir.join("name_on.cd"), bytes).unwrap(),
        None => std::fs::write(dir.join("name_on.none"), b"").unwrap(),
    }
    std::fs::write(dir.join("name_on.info"), format!("trap_code={:?}\n", err.as_trap_code())).unwrap();
}
