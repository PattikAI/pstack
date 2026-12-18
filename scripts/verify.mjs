import { readFileSync, readdirSync } from "node:fs";
import { createHash } from "node:crypto";
import lock from "../imports.lock.json" with { type: "json" };
const verify = (path, expected) => {
  if (
    createHash("sha256").update(readFileSync(path)).digest("hex") !== expected
  )
    throw Error("Import changed: " + path);
};
verify("sources.json", lock.sources);
for (const [path, hash] of Object.entries(lock.files)) verify(path, hash);
for (const folder of ["lt-pstack", "matt-pocock"]) {
  const files = readdirSync(folder, {
    recursive: true,
    withFileTypes: true,
  }).filter((e) => e.isFile());
  for (const file of files) {
    const path = (file.parentPath + "/" + file.name).replaceAll("\\", "/");
    if (!Object.hasOwn(lock.files, path))
      throw Error("Unexpected import: " + path);
  }
  console.log(
    folder,
    files.filter((e) => e.name === "SKILL.md").length,
    "skills verified",
  );
}
