// Explicit batch policies apply only to new, untouched proposals.
import { readFileSync, writeFileSync } from "node:fs";
import { parse, change, complete } from "./model.mjs";
const [source, destination, threshold] = process.argv.slice(2);
const project = parse(readFileSync(source, "utf8"));
if (
  project.history.length ||
  !project.originals.every((o) => o.parallel?.format === "bhaashik.parallel/1")
)
  throw Error("Expected parallel proposals");
if (threshold !== undefined) {
  const min = Number(threshold);
  if (!Number.isFinite(min) || min < 0 || min > 1)
    throw Error("Expected a calibrated minimum score from 0 to 1");
  project.rows.forEach((row, i) => {
    const info = project.originals[i].parallel;
    if (
      info.method === "dp" &&
      info.flags.length === 0 &&
      Number.isFinite(info.score) &&
      info.score >= min &&
      complete(row) &&
      row.source.length === 1 &&
      row.target.length === 1
    )
      change(
        project,
        i,
        "Approved",
        "automatic · DP minimum " + min,
        {},
        "verify",
      );
  });
}
writeFileSync(destination, JSON.stringify(project), { flag: "wx" });
