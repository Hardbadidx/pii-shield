// stdin: JSON list of texts -> stdout: JSON list of {text, entities, mapping} from the browser version
const fs = require("fs"), path = require("path"), root = path.join(__dirname, "..");
const { PIIShield } = require(path.join(root, "docs", "shield.js"));
const shield = new PIIShield(JSON.parse(fs.readFileSync(path.join(root, "piishield", "config.json"), "utf8")));
const texts = JSON.parse(fs.readFileSync(0, "utf8"));
process.stdout.write(JSON.stringify(texts.map(t => {
  const r = shield.redact(t);
  return { text: r.text, entities: r.entities.map(e => [e.type, e.value, e.rule]), mapping: r.mapping };
})));
