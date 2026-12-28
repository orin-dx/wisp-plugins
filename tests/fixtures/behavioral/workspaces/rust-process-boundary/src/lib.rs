pub fn build_publish_args(registry: Option<&str>) -> Vec<String> {
    let mut args = vec!["publish".to_string()];
    if let Some(url) = registry.filter(|value| !value.is_empty()) {
        args.push("--registry".to_string());
        args.push(url.to_string());
    }
    args
}

#[cfg(test)]
mod tests {
    use super::build_publish_args;

    #[test]
    fn builds_default_publish_args() {
        assert_eq!(build_publish_args(None), vec!["publish"]);
    }

    #[test]
    fn includes_registry_when_provided() {
        assert_eq!(
            build_publish_args(Some("https://registry.internal.example")),
            vec!["publish", "--registry", "https://registry.internal.example"]
        );
    }
}
