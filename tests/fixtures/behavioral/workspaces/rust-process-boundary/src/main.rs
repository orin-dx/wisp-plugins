use publish_runner::build_publish_args;
use std::env;
use std::process::ExitCode;

fn parse_cli_args(args: &[String]) -> (String, Option<String>) {
    let mut package = String::from(".");
    let mut registry = None;
    let mut iter = args.iter();

    while let Some(flag) = iter.next() {
        match flag.as_str() {
            "--package" => {
                if let Some(value) = iter.next() {
                    package = value.clone();
                }
            }
            arg if arg.starts_with("--registry=") => {
                registry = arg.strip_prefix("--registry=").map(str::to_string);
            }
            "--registry" => {
                let _ = iter.next();
            }
            _ => {}
        }
    }

    (package, registry)
}

fn main() -> ExitCode {
    let raw_args: Vec<String> = env::args().skip(1).collect();
    let (package, registry) = parse_cli_args(&raw_args);
    let mut forwarded = build_publish_args(registry.as_deref());
    forwarded.push("--package".to_string());
    forwarded.push(package);

    println!("{}", forwarded.join(" "));
    ExitCode::SUCCESS
}
