// The UI labels overlay: a development tool that names the parts of a screen.
//
// A UI label is the name that a person and an agent use for one part of a screen. The
// screens carry the names as data-ui and data-ui-key attributes. This file draws those
// names over the running app and copies a reference when a name is clicked. A reference is
// what a person pastes to say which part they mean, such as `board.card[PRJ-42] on /p/PRJ`.
// The checker (ui-labels.mjs) finds the name in the code.
//
// Load this file only in a development or preview build, through a dynamic import inside
// a condition that the bundler resolves at build time. The checker's --absent-from fails
// a production build that contains OVERLAY_MARK.
//
// The overlay draws nothing in the app's own tree. It reads the attributes and draws its
// boxes in one element of its own, so it cannot change what a screen renders. It needs a
// browser DOM and nothing else: no framework and no package.

/** The overlay's element carries this. Keep it equal to OVERLAY_MARK in ui-labels.mjs. */
export const OVERLAY_MARK = "ui-labels-overlay";

// The colours fall back to fixed values. Set these custom properties on :root to use the
// app's own palette.
const ACCENT = "var(--ui-labels-accent,#7c3aed)";
const ON_ACCENT = "var(--ui-labels-on-accent,#ffffff)";
const PANEL = "var(--ui-labels-panel,#111827)";
const PANEL_TEXT = "var(--ui-labels-panel-text,#f9fafb)";
const PANEL_LINE = "var(--ui-labels-panel-line,#4b5563)";

/** `hover` names the part under the pointer. `all` names every part with a two-word name. */
export const LABEL_MODES = ["hover", "all"] as const;
export type LabelMode = (typeof LABEL_MODES)[number];

export interface Label {
	readonly name: string;
	/** Which one, when the part repeats: a work item's key, a row's identifier. */
	readonly key?: string;
}

/** What the overlay needs from the app: the mode, a way to change it, and the page. */
export interface LabelsHost {
	mode(): LabelMode | undefined;
	setMode(mode: LabelMode | undefined): void;
	/** Calls `listener` whenever the mode changed; returns how to stop. */
	onChange(listener: () => void): () => void;
	/** The page, as a reference names it: the path and its search without `labels`. */
	where(): string;
	/** Whether an element is on screen. The default measures it; a test's DOM has no layout. */
	isVisible?(element: Element): boolean;
}

/** Reads a `labels` value. `1` is short for `hover`; anything unknown is off. */
export function parseLabelMode(value: unknown): LabelMode | undefined {
	if (value === "all") return "all";
	if (value === "hover" || value === 1 || value === "1" || value === true) return "hover";
	return undefined;
}

/** Off, then under the pointer, then every name, then off again: what Alt+L steps through. */
export function nextLabelMode(mode: LabelMode | undefined): LabelMode | undefined {
	if (mode === undefined) return "hover";
	return mode === "hover" ? "all" : undefined;
}

/** The page a reference was copied on: the address without the overlay's own parameter. */
export function whereOf(pathname: string, search: string): string {
	const params = new URLSearchParams(search);
	params.delete("labels");
	const rest = params.toString();
	return rest === "" ? pathname : `${pathname}?${rest}`;
}

export function labelOf(element: Element): Label | null {
	const name = element.getAttribute("data-ui");
	if (!name) return null;
	const key = element.getAttribute("data-ui-key");
	return key ? { name, key } : { name };
}

export const labelText = ({ name, key }: Label): string => (key === undefined ? name : `${name}[${key}]`);

/** The labelled parts an element sits in, outermost first, ending with its own. */
export function labelChain(element: Element): readonly Element[] {
	const chain: Element[] = [];
	for (let at = element.closest("[data-ui]"); at; at = at.parentElement?.closest("[data-ui]") ?? null)
		chain.unshift(at);
	return chain;
}

/**
 * What a person pastes: `board.card[PRJ-42] on /p/PRJ`. A part that repeats without a key of
 * its own says which one it is in: `board.card.facts in board.card[PRJ-42] on /p/PRJ`.
 */
export function labelRef(element: Element, where: string): string {
	const chain = labelChain(element).map(labelOf);
	const own = chain.pop();
	if (!own) return "";
	const within = own.key === undefined ? chain.reverse().find((label) => label?.key !== undefined) : undefined;
	return `${labelText(own)}${within ? ` in ${labelText(within)}` : ""} on ${where}`;
}

const STORE_KEY = "ui-labels";

/**
 * A host that needs nothing from the app's router. The mode lives in sessionStorage, so it
 * stays across pages in one tab. `?labels=hover`, `?labels=all` or `?labels=off` in the
 * address sets it when the page loads, so a link can open the app with the names shown.
 * An app that wants the mode in its router's address passes its own LabelsHost instead.
 */
export function sessionHost(win: Window = window): LabelsHost {
	const listeners = new Set<() => void>();
	let memory: LabelMode | undefined;
	// Storage throws in some frames and private windows; the mode then lasts for one page.
	const read = (): LabelMode | undefined => {
		try {
			return parseLabelMode(win.sessionStorage.getItem(STORE_KEY));
		} catch {
			return memory;
		}
	};
	const write = (mode: LabelMode | undefined) => {
		memory = mode;
		try {
			if (mode) win.sessionStorage.setItem(STORE_KEY, mode);
			else win.sessionStorage.removeItem(STORE_KEY);
		} catch {
			// The mode stays in `memory`.
		}
	};
	const asked = new URLSearchParams(win.location.search).get("labels");
	if (asked !== null) write(parseLabelMode(asked));
	return {
		mode: read,
		setMode(mode) {
			write(mode);
			for (const listener of listeners) listener();
		},
		onChange(listener) {
			listeners.add(listener);
			return () => listeners.delete(listener);
		},
		where: () => whereOf(win.location.pathname, win.location.search),
	};
}

const ROOT_STYLE =
	"position:fixed;inset:0;z-index:2147483647;pointer-events:none;font:500 10px/1.3 ui-monospace,SFMono-Regular,Menlo,monospace;";
const BOX_STYLE = `position:fixed;box-sizing:border-box;border-radius:2px;border:1px solid ${ACCENT};`;
const TAG_STYLE = `position:fixed;pointer-events:auto;cursor:copy;margin:0;border:0;border-radius:3px;padding:1px 4px;white-space:nowrap;font:inherit;background:${ACCENT};color:${ON_ACCENT};opacity:0.94;`;
const PANEL_STYLE = `position:fixed;left:50%;bottom:8px;transform:translateX(-50%);max-width:min(92vw,60rem);display:flex;flex-wrap:wrap;align-items:center;gap:4px 6px;pointer-events:auto;border:1px solid ${PANEL_LINE};border-radius:6px;padding:5px 8px;font-size:11px;background:${PANEL};color:${PANEL_TEXT};`;
const TAG_HEIGHT = 15;

/**
 * Starts the overlay and returns how to stop it. While the mode is off it listens for
 * Alt+L and nothing else.
 */
export function installUiLabels(host: LabelsHost = sessionHost(), doc: Document = document): () => void {
	const view = doc.defaultView;
	if (!view) return () => {};
	const win = view;
	const isVisible =
		host.isVisible ??
		((element: Element) => {
			const rect = element.getBoundingClientRect();
			return (
				rect.width > 0 &&
				rect.height > 0 &&
				rect.bottom > 0 &&
				rect.right > 0 &&
				rect.top < win.innerHeight &&
				rect.left < win.innerWidth
			);
		});

	const root = doc.createElement("div");
	root.setAttribute("data-ui-overlay", OVERLAY_MARK);
	root.setAttribute("aria-hidden", "true");
	root.style.cssText = ROOT_STYLE;
	const boxes = doc.createElement("div");
	const panel = doc.createElement("div");
	panel.style.cssText = PANEL_STYLE;
	root.append(boxes, panel);

	let mode: LabelMode | undefined;
	let hovered: Element | null = null;
	let note = "";
	let frame = 0;

	const say = (text: string) => {
		note = text;
		drawPanel();
	};
	const copy = (element: Element) => {
		const ref = labelRef(element, host.where());
		if (!ref) return;
		const blocked = () => say(`Copy this by hand: ${ref}`);
		const clipboard = win.navigator.clipboard;
		if (!clipboard) blocked();
		else clipboard.writeText(ref).then(() => say(`Copied ${ref}`), blocked);
	};
	const button = (element: Element, style: string) => {
		const label = labelOf(element);
		const tag = doc.createElement("button");
		tag.type = "button";
		tag.tabIndex = -1;
		tag.textContent = label ? labelText(label) : "";
		tag.style.cssText = style;
		tag.addEventListener("click", (event) => {
			event.stopPropagation();
			copy(element);
		});
		return tag;
	};

	function drawPanel() {
		panel.replaceChildren();
		if (hovered) {
			labelChain(hovered).forEach((element, index) => {
				if (index > 0) panel.append("›");
				panel.append(button(element, `${TAG_STYLE}position:static;`));
			});
		}
		const text = doc.createElement("span");
		text.style.cssText = "user-select:all;opacity:0.85;";
		text.textContent =
			note ||
			(mode === "all"
				? "The larger parts are named; point at one to name the parts inside it. Click a name to copy it. Alt+L changes the mode."
				: "Point at a part to see its name. Click a name here, or Alt+click the part, to copy it. Alt+L changes the mode.");
		panel.append(text);
	}

	function draw() {
		boxes.replaceChildren();
		if (!mode) return;
		// With every part named at once a dense screen is unreadable, so "all" names the parts
		// with a two-word name and leaves a detail (area.part.detail) to the pointer.
		const named =
			mode === "all"
				? [...doc.querySelectorAll("[data-ui]")].filter(
						(element) => element !== hovered && labelOf(element)?.name.split(".").length === 2 && isVisible(element),
					)
				: [];
		// The part under the pointer first, so that its name keeps the corner.
		const parts = hovered ? [hovered, ...named] : named;
		const placed: { left: number; top: number; width: number }[] = [];
		for (const element of parts) {
			const rect = element.getBoundingClientRect();
			const box = doc.createElement("div");
			box.style.cssText = `${BOX_STYLE}left:${rect.left}px;top:${rect.top}px;width:${rect.width}px;height:${rect.height}px;${element === hovered ? "border-width:2px;" : "opacity:0.55;"}`;
			const tag = button(element, TAG_STYLE);
			// A part and the first part inside it share a corner: step down until the name is clear.
			const width = (tag.textContent?.length ?? 0) * 6.2 + 10;
			const left = Math.max(0, Math.min(rect.left, win.innerWidth - width));
			// Half over the part's top edge, so that the name hides less of what is inside.
			let top = Math.max(0, rect.top - TAG_HEIGHT / 2);
			while (
				placed.some(
					(other) =>
						Math.abs(other.top - top) < TAG_HEIGHT && other.left < left + width && left < other.left + other.width,
				)
			)
				top += TAG_HEIGHT;
			placed.push({ left, top, width });
			tag.style.left = `${left}px`;
			tag.style.top = `${top}px`;
			boxes.append(box, tag);
		}
		drawPanel();
	}
	const redrawSoon = () => {
		if (frame) return;
		frame = win.requestAnimationFrame(() => {
			frame = 0;
			draw();
		});
	};

	const inOverlay = (target: EventTarget | null) => target instanceof win.Node && root.contains(target);
	const onPointer = (event: Event) => {
		if (!mode || inOverlay(event.target)) return;
		const next = event.target instanceof win.Element ? event.target.closest("[data-ui]") : null;
		if (next === hovered) return;
		hovered = next;
		note = "";
		draw();
	};
	// Alt+click names the part and does nothing else: the press must not reach the part.
	const onPress = (event: MouseEvent) => {
		if (!mode || !event.altKey || inOverlay(event.target)) return;
		const part = event.target instanceof win.Element ? event.target.closest("[data-ui]") : null;
		if (!part) return;
		event.preventDefault();
		event.stopImmediatePropagation();
		if (event.type === "click") copy(part);
	};
	const PRESSES = ["pointerdown", "mousedown", "pointerup", "mouseup", "click"] as const;
	// The overlay's own changes must not make it draw again.
	const observer = new win.MutationObserver((changes) => {
		if (changes.some((change) => !root.contains(change.target))) redrawSoon();
	});

	const start = () => {
		doc.body.append(root);
		doc.addEventListener("pointerover", onPointer, true);
		for (const type of PRESSES) doc.addEventListener(type, onPress as EventListener, true);
		doc.addEventListener("scroll", redrawSoon, true);
		win.addEventListener("resize", redrawSoon);
		observer.observe(doc.body, { childList: true, subtree: true, attributes: true });
	};
	const stop = () => {
		root.remove();
		doc.removeEventListener("pointerover", onPointer, true);
		for (const type of PRESSES) doc.removeEventListener(type, onPress as EventListener, true);
		doc.removeEventListener("scroll", redrawSoon, true);
		win.removeEventListener("resize", redrawSoon);
		observer.disconnect();
		if (frame) win.cancelAnimationFrame(frame);
		frame = 0;
		hovered = null;
		note = "";
	};
	const follow = () => {
		const next = host.mode();
		if (next === mode) return;
		if (next && !mode) start();
		if (!next && mode) stop();
		mode = next;
		hovered = null;
		note = "";
		draw();
	};
	// event.code, not event.key: on a Mac, Option+L types another character.
	const onKey = (event: KeyboardEvent) => {
		if (!event.altKey || event.ctrlKey || event.metaKey || event.code !== "KeyL") return;
		event.preventDefault();
		host.setMode(nextLabelMode(host.mode()));
	};

	doc.addEventListener("keydown", onKey);
	const unsubscribe = host.onChange(follow);
	follow();
	return () => {
		unsubscribe();
		doc.removeEventListener("keydown", onKey);
		if (mode) stop();
		mode = undefined;
	};
}
