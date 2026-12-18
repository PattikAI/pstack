import { execFileSync } from "node:child_process";
import {
  existsSync,
  mkdirSync,
  writeFileSync,
  readFileSync,
  mkdtempSync,
} from "node:fs";
import { dirname } from "node:path";
import { createHash } from "node:crypto";
import sources from "../sources.json" with { type: "json" };

const mode = process.argv[2];
if (!["preview", "check", "init"].includes(mode))
  throw Error("Expected preview, check or init");
mkdirSync(".sources", { recursive: true });
const root = mode === "preview" ? mkdtempSync(".sources/preview-") : ".";
const hashes = {};
const digest = (data) => createHash("sha256").update(data).digest("hex");

function portable(text) {
  const [, header, body] = text.match(/^---\n([\s\S]*?)\n---\n([\s\S]*)$/);
  const name = header.match(/^name: (.*)$/m)[1];
  const note =
    "> Portable use takes precedence over host-specific steps below. Resolve /skills by reading sibling SKILL.md files. Use available tools and permitted models. If delegation is unavailable or unauthorized, run separate passes yourself and disclose the limitation. Use accessible history only. Skip missing integrations and report any verification gap. Never require Cursor, write its settings, or enable automation without explicit authorization.";
  const setup =
    "# Configure pstack\n\nList the models and reasoning settings the current host actually exposes. Ask for role preferences and budget. If there is only one model, use it for every role. Return the mapping in chat and use it for this session. Persist it only when requested, in the host’s supported project instructions. If a role requires independent review that the host cannot provide, flag that limitation.";
  return (
    "---\n" +
    header.replace(/^(icon|color|paths): .*\n?/gm, "").trimEnd() +
    "\n---\n\n" +
    note +
    "\n\n" +
    (name === "setup-pstack" ? setup + "\n" : body.trimStart())
  );
}

for (const [folder, source] of Object.entries(sources)) {
  const lt = folder === "lt-pstack";
  const dir = ".sources/" + (lt ? "lt" : "mp");
  const url = "https://github.com/" + source.repo + ".git";
  const git = (...args) =>
    execFileSync("git", ["-C", dir, ...args], { encoding: "utf8" }).trim();
  if (mode === "check") {
    const latest = execFileSync("git", ["ls-remote", url, "HEAD"], {
      encoding: "utf8",
    }).split(/\s/)[0];
    console.log(
      folder,
      latest === source.commit ? "current" : "available " + latest,
    );
    continue;
  }
  if (!existsSync(dir))
    execFileSync("git", ["clone", "--no-checkout", "--depth=1", url, dir]);
  if (git("rev-parse", "HEAD") !== source.commit)
    git("fetch", "--depth=1", url, source.commit);
  const paths = lt
    ? ["pstack"]
    : [
        "LICENSE",
        ...["engineering", "productivity"].flatMap((group) =>
          source[group].map((name) => "skills/" + group + "/" + name),
        ),
      ];
  const files = git("ls-tree", "-r", source.commit, "--", ...paths).split("\n");
  const entries = [];
  for (const line of files) {
    const [, perm, sha, path] = line.match(
      /^(100644|100755) blob (\w+)\t(.+)$/,
    );
    if (
      lt &&
      /^pstack\/(\.cursor-plugin\/|plugin.json$|\.gitignore$)/.test(path)
    )
      continue;
    const target =
      folder +
      "/" +
      (lt ? path.slice(7) : path.replace(/^skills\/[^/]+\//, ""));
    entries.push({ path, target, perm, sha });
  }
  for (const path of paths)
    if (!entries.some((e) => e.path === path || e.path.startsWith(path + "/")))
      throw Error("Missing " + path);
  const blobs = execFileSync("git", ["-C", dir, "cat-file", "--batch"], {
    input: entries.map((e) => e.sha + "\n").join(""),
    maxBuffer: 128 * 1024 * 1024,
  });
  let pos = 0;
  for (const { target, perm } of entries) {
    const end = blobs.indexOf(10, pos);
    const size = Number(blobs.toString("ascii", pos, end).split(" ")[2]);
    if (!Number.isInteger(size)) throw Error(target);
    let data = blobs.subarray(end + 1, end + 1 + size);
    pos = end + size + 2;
    if (lt && target.endsWith("/SKILL.md"))
      data = Buffer.from(portable(data.toString()));
    const dest = root + "/" + target;
    mkdirSync(dirname(dest), { recursive: true });
    writeFileSync(dest, data, { flag: "wx", mode: parseInt(perm, 8) });
    hashes[target] = digest(data);
  }
}
if (mode !== "check") {
  writeFileSync(
    root + "/imports.lock.json",
    JSON.stringify(
      { sources: digest(readFileSync("sources.json")), files: hashes },
      null,
      2,
    ) + "\n",
    { flag: "wx" },
  );
  console.log(root, Object.keys(hashes).length, "files");
}
