use std::fs;

pub fn run(file_path: &str) {
    let contents = fs::read_to_string(file_path).expect("File not found");

    let _ = contents; // TODO: parse the input

    println!("Part 1 Answer:");
    println!("Part 2 Answer:");
}
