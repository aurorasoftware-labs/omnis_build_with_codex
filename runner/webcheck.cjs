/* Trusted source validation, invoked only inside the restricted container. */
const fs = require('fs');
const { HtmlValidate } = require('/usr/local/lib/node_modules/html-validate');
const css = require('/usr/local/lib/node_modules/css-tree');
(async () => {
  let errors = 0;
  const validator = new HtmlValidate({ extends: ['html-validate:recommended'] });
  for (const file of process.argv.slice(2)) {
    const source = fs.readFileSync(file, 'utf8');
    if (file.endsWith('.css')) {
      try { css.parse(source, { positions: true, onParseError: e => { throw e; } }); }
      catch (e) { errors++; console.log(`${file}: ${e.message}`); }
    } else {
      const report = await validator.validateString(source, file);
      for (const result of report.results) for (const m of result.messages) {
        if (m.severity === 2) errors++;
        console.log(`${file}:${m.line}:${m.column} ${m.message}`);
      }
    }
  }
  process.exitCode = errors ? 1 : 0;
})().catch(e => { console.error(e.message); process.exitCode = 1; });
