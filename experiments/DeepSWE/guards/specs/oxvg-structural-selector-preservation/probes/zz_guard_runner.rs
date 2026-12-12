//! Guard runner: reads GUARD_IN (svg file) and GUARD_CONFIG (jobs json, may be empty => defaults),
//! prints optimised svg between markers.
use oxvg_ast::{
    parse::roxmltree::{parse_with_options, ParsingOptions},
    serialize::{Node as _, Options, Space},
    visitor::Info,
};
use oxvg_optimiser::Jobs;

#[test]
fn zz_guard_run() {
    let input_path = match std::env::var("GUARD_IN") {
        Ok(v) => v,
        Err(_) => return,
    };
    let svg = std::fs::read_to_string(input_path).unwrap();
    let cfg = std::env::var("GUARD_CONFIG").unwrap_or_default();
    let jobs: Jobs = if cfg.trim().is_empty() {
        Jobs::default()
    } else {
        serde_json::from_str(&cfg).unwrap()
    };
    let out = parse_with_options(
        &svg,
        ParsingOptions { allow_dtd: true, ..ParsingOptions::default() },
        |dom, allocator| {
            jobs.run(dom, &Info::new(allocator)).map_err(|e| format!("{e}"))?;
            dom.serialize_with_options(Options {
                trim_whitespace: Space::Default,
                minify: true,
                ..Options::pretty()
            })
            .map_err(|e| format!("{e}"))
        },
    );
    match out {
        Ok(Ok(s)) => println!("<<<GUARD_OUT\n{s}\nGUARD_OUT>>>"),
        Ok(Err(e)) => println!("<<<GUARD_ERR\n{e}\nGUARD_ERR>>>"),
        Err(e) => println!("<<<GUARD_ERR\nparse: {e:?}\nGUARD_ERR>>>"),
    }
}
