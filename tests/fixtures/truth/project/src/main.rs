use std::{env, fs, process};

fn main() {
    let mode = env::args().nth(1).expect("missing hook mode");
    let line = fs::read_to_string("setting.txt").expect("missing setting.txt");
    match mode.as_str() {
        "structure" if line.trim() != "enabled=true" => {
            eprintln!("setting.txt:1: invalid setting");
            process::exit(1);
        }
        "style" if line.trim_end_matches('\n') != line.trim_end() => {
            eprintln!("setting.txt:1: trailing whitespace");
            process::exit(1);
        }
        "structure" | "style" => println!("checked setting.txt ({mode})"),
        _ => panic!("unknown hook mode"),
    }
}

#[test]
fn check_sum() {
    assert_eq!(fleet_math::sum(2, 3), 5, "fixture: incorrect Rust sum");
}
