const fs = require('fs');
const html = fs.readFileSync('web/index.html', 'utf8');
const script = html.match(/<script>([\s\S]*?)<\/script>/)[1];
try {
    new Function(script);
    console.log("No syntax errors found.");
} catch (e) {
    console.error("Syntax Error:", e);
}
