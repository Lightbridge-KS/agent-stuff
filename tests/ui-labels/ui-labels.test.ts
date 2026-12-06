// Behavioral tests for the ui-labels skill's overlay template (assets/ui-labels.ts): the
// reference grammar, the overlay's modes, copy, and clean-up, and the session host.
//
//   pnpm install --frozen-lockfile --ignore-scripts && pnpm test
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
// The .ts extension is explicit: the checker (ui-labels.mjs) sits beside the overlay, and a
// resolver that tries .mjs first would load it instead.
import {
	installUiLabels,
	type LabelMode,
	labelChain,
	labelRef,
	nextLabelMode,
	OVERLAY_MARK,
	parseLabelMode,
	sessionHost,
	whereOf,
} from "../../plugins/experiment/skills/ui-labels/assets/ui-labels.ts";

const PAGE = `
	<main data-ui="board.lanes">
		<section data-ui="board.column" data-ui-key="Ready">
			<article data-ui="board.card" data-ui-key="PRJ-57">
				<div data-ui="board.card.facts"><span id="counter">0/1</span></div>
			</article>
		</section>
		<p id="plain">no name here</p>
	</main>`;

/** A host the test controls: the mode, and the listeners the app would call. */
function host(initial?: LabelMode) {
	let mode = initial;
	const listeners = new Set<() => void>();
	return {
		mode: () => mode,
		setMode: vi.fn((next: LabelMode | undefined) => {
			mode = next;
			for (const listener of listeners) listener();
		}),
		onChange: (listener: () => void) => {
			listeners.add(listener);
			return () => listeners.delete(listener);
		},
		where: () => "/p/PRJ",
		// happy-dom lays nothing out, so every part counts as on screen.
		isVisible: () => true,
		listeners,
	};
}

/** A window with only what the session host reads. */
function fakeWindow(search: string, store = new Map<string, string>()): Window {
	return {
		location: { pathname: "/p/PRJ", search },
		sessionStorage: {
			getItem: (key: string) => store.get(key) ?? null,
			setItem: (key: string, value: string) => void store.set(key, value),
			removeItem: (key: string) => void store.delete(key),
		},
	} as unknown as Window;
}

const overlay = () => document.querySelector(`[data-ui-overlay="${OVERLAY_MARK}"]`);
const tags = () => [...(overlay()?.querySelectorAll("button") ?? [])];
const names = () => tags().map((button) => button.textContent);
const part = (selector: string) => document.querySelector(selector) as HTMLElement;
const settle = () => new Promise((resolve) => setTimeout(resolve, 0));
const pressAltL = () => document.dispatchEvent(new KeyboardEvent("keydown", { code: "KeyL", altKey: true }));

let writeText: ReturnType<typeof vi.fn>;
let uninstall: () => void = () => {};
beforeEach(() => {
	document.body.innerHTML = PAGE;
	sessionStorage.clear();
	writeText = vi.fn().mockResolvedValue(undefined);
	vi.stubGlobal("navigator", { ...navigator, clipboard: { writeText } });
});
afterEach(() => {
	uninstall();
	uninstall = () => {};
	vi.unstubAllGlobals();
	document.body.innerHTML = "";
});

describe("a reference", () => {
	it("names the part, which one, and the page", () => {
		expect(labelRef(part('[data-ui="board.card"]'), "/p/PRJ")).toBe("board.card[PRJ-57] on /p/PRJ");
		expect(labelRef(part('[data-ui="board.lanes"]'), "/p/PRJ")).toBe("board.lanes on /p/PRJ");
	});

	it("says which repeated part a detail is in", () => {
		expect(labelRef(part('[data-ui="board.card.facts"]'), "/p/PRJ")).toBe(
			"board.card.facts in board.card[PRJ-57] on /p/PRJ",
		);
		expect(labelRef(part("#plain"), "/p/PRJ")).toBe("board.lanes on /p/PRJ");
	});

	it("lists the parts an element sits in, outermost first", () => {
		expect(labelChain(part("#counter")).map((element) => element.getAttribute("data-ui"))).toEqual([
			"board.lanes",
			"board.column",
			"board.card",
			"board.card.facts",
		]);
	});
});

describe("the mode", () => {
	it("reads a labels value, with 1 short for hover and anything unknown off", () => {
		expect(["hover", "1", 1, true, "all"].map(parseLabelMode)).toEqual(["hover", "hover", "hover", "hover", "all"]);
		expect(["off", "0", "", null, undefined].map(parseLabelMode)).toEqual(Array(5).fill(undefined));
	});

	it("steps off, hover, all, off", () => {
		expect(nextLabelMode(undefined)).toBe("hover");
		expect(nextLabelMode("hover")).toBe("all");
		expect(nextLabelMode("all")).toBeUndefined();
	});

	it("leaves the labels parameter out of the page", () => {
		expect(whereOf("/p/PRJ", "?labels=all")).toBe("/p/PRJ");
		expect(whereOf("/p/PRJ", "?tab=2&labels=hover")).toBe("/p/PRJ?tab=2");
	});
});

describe("the overlay", () => {
	it("draws nothing while the mode is off", () => {
		uninstall = installUiLabels(host());
		expect(overlay()).toBeNull();
	});

	it("names the larger parts in 'all', and a detail only under the pointer", () => {
		uninstall = installUiLabels(host("all"));
		expect(names()).toEqual(["board.lanes", "board.column[Ready]", "board.card[PRJ-57]"]);
		part("#counter").dispatchEvent(new Event("pointerover", { bubbles: true }));
		expect(names()).toContain("board.card.facts");
	});

	it("names the part under the pointer in 'hover', with the parts it sits in", () => {
		uninstall = installUiLabels(host("hover"));
		expect(names()).toEqual([]);
		part("#counter").dispatchEvent(new Event("pointerover", { bubbles: true }));
		// The part's own name, then the chain in the panel.
		expect(names()).toEqual([
			"board.card.facts",
			"board.lanes",
			"board.column[Ready]",
			"board.card[PRJ-57]",
			"board.card.facts",
		]);
	});

	it("copies a reference when a name is clicked", async () => {
		uninstall = installUiLabels(host("all"));
		tags()[2]?.click();
		await settle();
		expect(writeText).toHaveBeenCalledWith("board.card[PRJ-57] on /p/PRJ");
		expect(overlay()?.textContent).toContain("Copied board.card[PRJ-57] on /p/PRJ");
	});

	it("copies on Alt+click, and keeps the click from the part", async () => {
		uninstall = installUiLabels(host("hover"));
		const reached = vi.fn();
		part("#counter").addEventListener("click", reached);
		part("#counter").dispatchEvent(new MouseEvent("click", { bubbles: true, cancelable: true, altKey: true }));
		await settle();
		expect(writeText).toHaveBeenCalledWith("board.card.facts in board.card[PRJ-57] on /p/PRJ");
		expect(reached).not.toHaveBeenCalled();
		// A plain click is the app's.
		part("#counter").dispatchEvent(new MouseEvent("click", { bubbles: true, cancelable: true }));
		expect(reached).toHaveBeenCalledTimes(1);
	});

	it("shows the reference to copy by hand when the clipboard is blocked", async () => {
		writeText.mockRejectedValue(new Error("denied"));
		uninstall = installUiLabels(host("all"));
		tags()[0]?.click();
		await settle();
		expect(overlay()?.textContent).toContain("Copy this by hand: board.lanes on /p/PRJ");
	});

	it("steps through the modes on Alt+L, and follows the host", () => {
		const address = host();
		uninstall = installUiLabels(address);
		pressAltL();
		expect(address.setMode).toHaveBeenLastCalledWith("hover");
		expect(overlay()).not.toBeNull();
		pressAltL();
		expect(address.setMode).toHaveBeenLastCalledWith("all");
		expect(names()).toContain("board.column[Ready]");
		pressAltL();
		expect(address.setMode).toHaveBeenLastCalledWith(undefined);
		expect(overlay()).toBeNull();
		// L alone, or with Ctrl, is not the shortcut.
		document.dispatchEvent(new KeyboardEvent("keydown", { code: "KeyL" }));
		document.dispatchEvent(new KeyboardEvent("keydown", { code: "KeyL", altKey: true, ctrlKey: true }));
		expect(address.setMode).toHaveBeenCalledTimes(3);
	});

	it("leaves nothing behind when it is removed", () => {
		const address = host("all");
		uninstall = installUiLabels(address);
		uninstall();
		uninstall = () => {};
		expect(overlay()).toBeNull();
		expect(address.listeners.size).toBe(0);
		pressAltL();
		expect(address.setMode).not.toHaveBeenCalled();
	});
});

describe("the session host", () => {
	it("is off with nothing in the address, and keeps a mode across pages", () => {
		const store = new Map<string, string>();
		const first = sessionHost(fakeWindow("", store));
		expect(first.mode()).toBeUndefined();
		const heard = vi.fn();
		const forget = first.onChange(heard);
		first.setMode("all");
		expect(heard).toHaveBeenCalledTimes(1);
		expect(sessionHost(fakeWindow("?tab=2", store)).mode()).toBe("all");
		forget();
		first.setMode(undefined);
		expect(heard).toHaveBeenCalledTimes(1);
	});

	it("takes the mode from the labels parameter, and leaves it out of the page", () => {
		const store = new Map([["ui-labels", "all"]]);
		const linked = sessionHost(fakeWindow("?labels=1&tab=2", store));
		expect(linked.mode()).toBe("hover");
		expect(linked.where()).toBe("/p/PRJ?tab=2");
		expect(sessionHost(fakeWindow("?labels=off", store)).mode()).toBeUndefined();
	});

	it("keeps the mode for one page when storage throws", () => {
		const win = {
			location: { pathname: "/", search: "?labels=all" },
			get sessionStorage(): Storage {
				throw new Error("denied");
			},
		} as unknown as Window;
		const blocked = sessionHost(win);
		expect(blocked.mode()).toBe("all");
		blocked.setMode(undefined);
		expect(blocked.mode()).toBeUndefined();
	});

	it("is the host when the overlay is installed with no argument", () => {
		uninstall = installUiLabels();
		expect(overlay()).toBeNull();
		pressAltL();
		expect(overlay()).not.toBeNull();
		expect(sessionStorage.getItem("ui-labels")).toBe("hover");
	});
});
