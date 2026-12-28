use nucleo::soma;

#[test]
fn soma_todos_os_valores() {
    assert_eq!(soma(&[2, 3, 5]), 10);
}
