"""Actual restricted-container acceptance with tiny trusted language fixtures.

Never executes fixture code on the host. No model/provider requests.
"""
import asyncio
import json
from backend.config import ROOT, Settings
from backend.sandbox import DockerRunner

FIXTURES = {
 'python': {'maths.py': 'def add(a,b): return a+b\n', 'test_maths.py': 'from maths import add\ndef test_add(): assert add(2,3)==5\n'},
 'javascript': {'math.js': 'exports.add = (a,b) => a + b;\n', 'test_math.js': "const {test}=require('node:test');const assert=require('node:assert/strict');test('addition',()=>assert.equal(require('./math').add(2,3),5));\n"},
 'typescript': {'math.ts': 'export const add = (a: number,b: number):number => a+b;\n', 'test_math.ts': "import {test} from 'node:test';import assert from 'node:assert/strict';import {add} from './math.js';test('addition',()=>assert.equal(add(2,3),5));\n"},
 'java': {'Maths.java': 'public class Maths { public static int add(int a,int b) {return a+b;} }', 'MathsTest.java': 'import org.junit.jupiter.api.Test;import static org.junit.jupiter.api.Assertions.*;class MathsTest {@Test void adds(){assertEquals(5,Maths.add(2,3));}}'},
 'kotlin': {'Maths.kt': 'fun add(a:Int,b:Int):Int = a+b', 'MathsTest.kt': 'import org.junit.jupiter.api.Test\nimport org.junit.jupiter.api.Assertions.assertEquals\nclass MathsTest { @Test fun adds() { assertEquals(5,add(2,3)) } }'},
 'c': {'math.c': 'int add(int a,int b){return a+b;}', 'test_math.c': '#include <assert.h>\nint add(int,int);int main(void){assert(add(2,3)==5);return 0;}'},
 'cpp': {'math.cpp': 'int add(int a,int b){return a+b;}', 'test_math.cpp': '#include <cassert>\nint add(int,int);int main(){assert(add(2,3)==5);return 0;}'},
 'rust': {'lib.rs': 'pub fn add(a:i32,b:i32)->i32{a+b}\n#[cfg(test)] mod tests{use super::*;#[test]fn adds(){assert_eq!(add(2,3),5);}}'},
 'go': {'math.go': 'package maths\nfunc Add(a,b int)int{return a+b}', 'math_test.go': 'package maths\nimport "testing"\nfunc TestAdd(t *testing.T){if Add(2,3)!=5{t.Fatal("wrong sum")}}'},
 'r': {'math.R': 'add <- function(a,b) a+b\n', 'test_math.R': 'source("math.R");stopifnot(add(2,3)==5)\n'},
 'html-css': {'index.html': '<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>Example</title></head><body><h1>Example</h1></body></html>', 'styles.css': 'body { color: #123456; }'},
}


async def main():
    settings = Settings(_env_file=None, runner_enabled=True, runner_image='omnis-runner:polyglot-v1', runner_memory_mb=1536, runner_timeout=180)
    runner, reports = DockerRunner(settings), {}
    for language, content in FIXTURES.items():
        try:
            report = await runner.execute([{'path': path, 'content': value} for path, value in content.items()])
        except Exception:
            # This helper only submits the tiny public fixtures above, not user code.
            error = ROOT / '.omnis' / 'runner-controller-error.json'
            if error.exists(): print(error.read_text()[-14000:], flush=True)
            raise
        reports[language] = report
        print(json.dumps({'profile': language, 'exit_code': report['exit_code'], 'counts': report['counts'], 'build_passed': report['build']['passed']}), flush=True)
        output = ROOT / '.omnis' / 'polyglot-acceptance.json'
        output.parent.mkdir(exist_ok=True)
        output.write_text(json.dumps({'scope': 'Trusted fixture Docker acceptance; not autonomous repair or arbitrary framework compatibility.', 'reports': reports}, indent=2))
        if report['exit_code'] or not report['build']['passed'] or (language != 'html-css' and report['counts']['tests'] < 1):
            raise SystemExit('Profile acceptance failed: ' + language + '. Inspect captured evidence; no pass claimed.')
    print('POLYGLOT_ACCEPTANCE_PASS')


if __name__ == '__main__':
    asyncio.run(main())
