use std::env;
use std::fs;


fn vowel_check(str_b: &str) -> bool{
    let mut num_vowel: u16 = 0;
    for char in str_b.chars(){
        match char {
            'a' => num_vowel+=1,
            'e' => num_vowel+=1,
            'i' => num_vowel+=1,
            'o' => num_vowel+=1,
            'u' => num_vowel+=1,
            _ => continue,
        }
    }
    num_vowel>2
}

fn double_check(str_b: &str) -> bool{
    let mut prev: char = ' ';
    for char in str_b.chars(){
        if prev==char{
            return true;
        }
        else {
            prev = char;
            continue;
        }
    }
    false
}

fn restricted_set_check(str_b: &str) -> bool{
    str_b.contains("ab") | str_b.contains("cd") 
    | str_b.contains("pq") | str_b.contains("xy")
}

fn part2_check1(str_b: &str) -> bool{

    let mut chars = str_b.char_indices().peekable();
    while let Some((start, _)) = chars.next() {
        if let Some(&(second_index, second_char)) = chars.peek() {
            let end = second_index + second_char.len_utf8();
            let pair = &str_b[start..end];
            if str_b[end..].contains(pair) {
                return true;
            }
        }
    }
    false
}

fn part2_check2(str_b: &str) -> bool{
    let mut prev1:char = ' ';
    let mut prev2:char = ' ';
    for char in str_b.chars() {
        if char == prev1{
            return true;
        }
        else {
            prev1 = prev2;
            prev2 = char;
        }
    }
    false
}
pub fn run(file_path: &str) {

    let args:Vec<String> = env::args().collect();

    // let file_path: &String = file_path;
    let content:String = fs::read_to_string(file_path).expect("File not Found\n");

    let mut answer_1:u32 = 0;
    let mut answer_2:u32 = 0;

    for line in content.split("\n"){
        if restricted_set_check(line.trim()){
            // println!("Naughty restricted {}", line);
            continue;
        }
        else if !double_check(line.trim()) {
            // println!("Naughty double {}",line);
            continue;            
        }
        else if !vowel_check(line.trim()) {
            // println!("Naughty vowel {}", line);
            continue;
        }
        else {
            // println!("Nice");
            answer_1+=1;
        }
    }
    println!("Hello, world! and answer of part 1 is {}",answer_1);

    for line in content.split("\n"){
        if !part2_check1(line.trim()) {
            // println!("Naughty check 1 {}",line);
            continue;            
        }
        else if !part2_check2(line.trim()) {
            // println!("Naughty check 2 {}", line);
            continue;
        }
        else {
            // println!("Nice");
            answer_2+=1;
        }
    }
    println!("Hello, world! and answer is {}",answer_2);
}
