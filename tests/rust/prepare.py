"""Cria fixtures locais novas; executar dentro do sandbox do laboratorio."""
import argparse
import json
import os
from pathlib import Path
import subprocess

parser = argparse.ArgumentParser()
parser.add_argument('--dest', type=Path, required=True)
parser.add_argument('--cargo', required=True)
args = parser.parse_args()
root = args.dest
if not root.is_absolute():
    parser.error('--dest deve ser absoluto e novo')
root.mkdir()  # Recusa destinos existentes, sem sobrescrita ou limpeza automatica.


def put(path, value):
    target = root / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(value)


def package(path, name, extra=''):
    put(path + '/Cargo.toml', '[package]\nname="' + name + '"\nversion="0.1.0"\nedition="2024"\n' + extra)


package('A biblioteca', 'library_a')
put('A biblioteca/src/lib.rs', '''pub mod nested;
pub struct Item { pub value: i32 }
pub trait Describe { fn describe(&self) -> String; }
impl Describe for Item { fn describe(&self) -> String { format!("{}", self.value) } }
pub fn public_add(a: i32, b: i32) -> i32 { a + b }
pub fn generic_echo<T: Clone>(value: &T) -> T { value.clone() }
#[cfg(test)] mod tests { #[test] fn adds() { assert_eq!(super::public_add(2,3),5); } }
''')
put('A biblioteca/src/nested/mod.rs', 'pub mod child;\n')
put('A biblioteca/src/nested/child.rs', 'pub fn double(value: i32) -> i32 { value * 2 }\n')
package('B aplicacao', 'application_b', '''default-run="beta"
[dependencies]
library_a={path="../A biblioteca"}
[[bin]]
name="alpha"
path="src/main.rs"
[[bin]]
name="beta"
path="src/bin/beta.rs"
''')
put('B aplicacao/src/main.rs', 'fn main() { println!("ALPHA:{}", library_a::public_add(2,3)); }\n')
put('B aplicacao/src/bin/beta.rs', 'fn main() { println!("BETA:{}", library_a::public_add(20,2)); }\n')
put('B aplicacao/tests/local.rs', '#[test] fn local() { assert_eq!(library_a::public_add(2,3),5); }\n')
put('C virtual/Cargo.toml', '[workspace]\nmembers=["app","core","tool"]\ndefault-members=["app"]\nresolver="3"\n')
package('C virtual/core', 'workspace_core')
put('C virtual/core/src/lib.rs', 'pub fn answer() -> i32 { 42 }\n')
package('C virtual/app', 'workspace_app', '''default-run="ws_beta"
[dependencies]
workspace_core={path="../core"}
library_a={path="../../A biblioteca"}
[[bin]]
name="ws_alpha"
path="src/main.rs"
[[bin]]
name="ws_beta"
path="src/bin/beta.rs"
''')
put('C virtual/app/src/main.rs', 'fn main() { println!("{}",workspace_core::answer()); }\n')
put('C virtual/app/src/bin/beta.rs', 'fn main() { println!("{}",workspace_core::answer()+1); }\n')
put('C virtual/app/examples/demo.rs', 'fn main() { println!("example"); }\n')
package('C virtual/tool', 'workspace_tool')
put('C virtual/tool/src/main.rs', 'fn main() { println!("tool"); }\n')
package('C raiz', 'root_package', '''[workspace]
members=["member"]
resolver="3"
[dependencies]
root_member={path="member"}
library_a={path="../A biblioteca"}
''')
put('C raiz/src/main.rs', 'fn main() { println!("{}",root_member::value()); }\n')
package('C raiz/member', 'root_member')
put('C raiz/member/src/lib.rs', 'pub fn value() -> i32 { 9 }\n')
package('metadata-probe', 'metadata_probe', '[dependencies]\nr03_absent_registry_dependency="=0.0.1"\n')
put('metadata-probe/src/lib.rs', 'pub fn value() {}\n')
put('invalid/Cargo.toml', '[package\ninvalid!\n')
(root / 'empty').mkdir()
(root / 'B-link').symlink_to(root / 'B aplicacao', target_is_directory=True)
put('slow-cargo', '#!/bin/sh\nexec /usr/bin/sleep 20\n')
(root / 'slow-cargo').chmod(0o755)
env = dict(os.environ, CARGO_NET_OFFLINE='true', RUSTUP_AUTO_INSTALL='0')
commands = []
for name in ['A biblioteca', 'B aplicacao', 'C virtual', 'C raiz']:
    for command in [[args.cargo, 'generate-lockfile', '--offline'], [args.cargo, 'fmt', '--all']]:
        done = subprocess.run(command, cwd=root / name, env=env, text=True, capture_output=True, timeout=30)
        commands.append({'command': command, 'cwd': str(root / name), 'code': done.returncode,
                         'stdout': done.stdout, 'stderr': done.stderr})
        if done.returncode:
            print(json.dumps(commands, ensure_ascii=False))
            raise SystemExit(done.returncode)
print(json.dumps({'fixtures': str(root), 'commands': commands}, ensure_ascii=False))
