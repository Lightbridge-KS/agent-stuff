#!/usr/bin/env node
// UI labels: every region and component of a screen that a person might point at carries
// data-ui="area.part" in the source. This lists the names with where each one is, and
// checks them. Run it from the repository root. It needs Node 20.1 or later, git, and no
// package.
//
//   node scripts/ui-labels.mjs [text]              list `name<TAB>file:line`; with text, only the names that contain it
//   node scripts/ui-labels.mjs --check             check that each name is well-formed, in a known area, a literal, and in one place
//   node scripts/ui-labels.mjs --absent-from DIR   check that a build in DIR does not contain the development overlay
//
// Exit codes: 0 = pass, or names listed. 1 = a check failed, or no name matched.
// 2 = wrong usage, or the script cannot read the sources.
import { execFileSync } from "node:child_process";
import { readdirSync, readFileSync } from "node:fs";
import { join } from "node:path";

// ---- Configuration: this repository's own values. ------------------------------------

// The folder that holds the screens' source, from the repository root.
const ROOT = "src";
// The source files that can carry a name.
const EXTENSIONS = [".tsx", ".jsx"];
// Files under ROOT that are not screens: tests, stories, component source from a vendor.
const EXCLUDE = [/\.test\./, /\.spec\./, /\.stories\./];
// The first part of a name: the screen or feature that owns the part. A new screen adds
// its area here. An empty list fails --check.
const AREAS = [];
// A component may hand the name it was given on to its own element. It declares a
// "data-ui" prop, optional or not, and the quoted name is where the component is used.
// The whole file is then free to compute data-ui.
const PASSES_ON = /["']data-ui["']\??:\s*string/;
// What the overlay puts on its element. Keep it equal to OVERLAY_MARK in the overlay file.
const OVERLAY_MARK = "ui-labels-overlay";

// ---- End of configuration. -----------------------------------------------------------

// area.part or area.part.detail, each part lower-case words joined by hyphens.
const NAME = /^[a-z][a-z0-9]*(-[a-z0-9]+)*(\.[a-z][a-z0-9]*(-[a-z0-9]+)*){1,2}$/;
// A quoted name on an element. A selector such as [data-ui="board.card"] is not a use, and
// neither is a Vue binding (:data-ui="…"), which COMPUTED reports.
const LITERAL = /(?<![[\w:-])data-ui=(["'])([^"']*)\1/g;
// A name that the code computes: JSX and Svelte braces, a Vue binding.
const COMPUTED = /(?<![[\w-])(?:data-ui=\{|:data-ui=)/;

/** A failure of the script itself, as opposed to a failed check. */
function fail(message) {
	console.error(`ui-labels: ${message}`);
	process.exit(2);
}

/** The screens' source: tracked or new, not ignored, and not excluded. Never empty. */
function sources() {
	let out;
	try {
		// -z: without it, git quotes a path that has a character outside ASCII.
		out = execFileSync("git", ["ls-files", "-z", "--cached", "--others", "--exclude-standard", "--", ROOT], {
			encoding: "utf8",
			stdio: ["ignore", "pipe", "pipe"],
		});
	} catch {
		fail(`git cannot list the files under ${ROOT}. Run this from the root of a git repository.`);
	}
	const files = out
		.split("\0")
		.filter((file) => EXTENSIONS.some((extension) => file.endsWith(extension)))
		.filter((file) => !EXCLUDE.some((pattern) => pattern.test(file)));
	// A check of no file would pass, and a gate would then prove nothing.
	if (files.length === 0)
		fail(
			`no source file under ${ROOT} ends in ${EXTENSIONS.join(" or ")}. Set ROOT and EXTENSIONS at the top of this script.`,
		);
	return files;
}

function scan() {
	const uses = [];
	const problems = [];
	for (const file of sources()) {
		let text;
		try {
			text = readFileSync(file, "utf8");
		} catch {
			continue; // Deleted in the working tree, still in the index.
		}
		const passesOn = PASSES_ON.test(text);
		text.split("\n").forEach((source, index) => {
			const line = index + 1;
			for (const match of source.matchAll(LITERAL)) uses.push({ name: match[2] ?? "", file, line });
			if (COMPUTED.test(source) && !passesOn)
				problems.push(
					`${file}:${line}: data-ui must be a quoted name, so that a search finds it. Put what varies in data-ui-key.`,
				);
		});
	}
	return { uses, problems };
}

function check() {
	if (AREAS.length === 0) {
		console.error("ui-labels: AREAS is empty. List this repository's areas at the top of this script.");
		return 1;
	}
	const { uses, problems } = scan();
	const byName = new Map();
	for (const use of uses) {
		byName.set(use.name, [...(byName.get(use.name) ?? []), use]);
		const at = `${use.file}:${use.line}`;
		if (!NAME.test(use.name))
			problems.push(
				`${at}: "${use.name}" is not a name. Write area.part or area.part.detail, in lower-case words joined by hyphens.`,
			);
		else if (!AREAS.includes(use.name.split(".")[0] ?? ""))
			problems.push(`${at}: "${use.name}" starts with an unknown area. The areas are: ${AREAS.join(", ")}.`);
	}
	for (const [name, places] of byName) {
		if (places.length < 2) continue;
		const where = places.map((use) => `${use.file}:${use.line}`).join(", ");
		problems.push(
			`"${name}" is in ${places.length} places (${where}). A name points at one place in the code: rename one, or put the name on the component they share and tell them apart with data-ui-key.`,
		);
	}
	if (problems.length > 0) {
		for (const problem of problems) console.error(`ui-labels: ${problem}`);
		return 1;
	}
	console.log(`ui-labels: ${byName.size} names, each well-formed and in one place`);
	return 0;
}

function list(filter) {
	const uses = scan()
		.uses.filter((use) => filter === undefined || use.name.includes(filter))
		.sort((a, b) => a.name.localeCompare(b.name));
	for (const use of uses) console.log(`${use.name}\t${use.file}:${use.line}`);
	if (uses.length === 0) {
		console.error(
			filter === undefined
				? `ui-labels: no data-ui name under ${ROOT}`
				: `ui-labels: no name contains "${filter}". Run it with no text to list them all.`,
		);
		return 1;
	}
	return 0;
}

function absentFrom(dir) {
	let files;
	try {
		files = readdirSync(dir, { recursive: true });
	} catch {
		fail(`cannot read ${dir}. Build first, then give the folder that holds the build.`);
	}
	const hits = files
		.filter((file) => /\.(js|mjs|html|css)$/.test(file))
		.filter((file) => readFileSync(join(dir, file), "utf8").includes(OVERLAY_MARK));
	if (hits.length > 0) {
		console.error(
			`ui-labels: the development overlay is in the build (${hits.map((file) => join(dir, file)).join(", ")}). Import the overlay only through a dynamic import, inside a condition that the bundler resolves to false in a production build.`,
		);
		return 1;
	}
	console.log(`ui-labels: the development overlay is not in ${dir}`);
	return 0;
}

const [first, second] = process.argv.slice(2);
if (first === "--check") process.exit(check());
else if (first === "--absent-from" && second) process.exit(absentFrom(second));
else if (first?.startsWith("--")) fail("usage: ui-labels.mjs [text] | --check | --absent-from DIR");
else process.exit(list(first));
