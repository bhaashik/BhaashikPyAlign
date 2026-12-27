// Compare adjudication units by origin, ignoring generated edit and token IDs.
import { parse } from "./model.mjs";
import { readFileSync, writeFileSync } from "node:fs";
import { pathToFileURL } from "node:url";
import { compare } from "./comparison.mjs";
export { compare };

if (
  process.argv[1] &&
  import.meta.url === pathToFileURL(process.argv[1]).href
) {
  const [a, b, out, flag] = process.argv.slice(2);
  if (!out || (flag && flag !== "--words"))
    throw Error(
      "Provide two review projects, report path and optional --words",
    );
  const load = (path) => parse(readFileSync(path, "utf8"));
  const report = compare(load(a), load(b), flag === "--words");
  writeFileSync(out, JSON.stringify(report, null, 2), { flag: "wx" });
  console.log(report.issues.length, "origins need attention");
}
