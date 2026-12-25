import validateSnapshot from "./snapshot-validator";

type Payload = {
  descriptor: { title: string; summary: string; handoff?: unknown };
  html: string;
  schema: object | null;
};
function element<T extends HTMLElement>(id: string): T {
  const result = document.getElementById(id);
  if (!result) throw Error(`Missing viewer element: ${id}`);
  return result as T;
}
const status = element("status");
const notice = element("notice");
const details = element("details");
const toggle = element("details-toggle");
toggle.onclick = () => {
  details.hidden = !details.hidden;
  toggle.setAttribute("aria-expanded", String(!details.hidden));
};
const frame = element<HTMLIFrameElement>("document");
const share = element<HTMLButtonElement>("share");
const review = element<HTMLDialogElement>("review");
const submit = element<HTMLButtonElement>("submit");
const refresh = element<HTMLButtonElement>("refresh");
const download = element<HTMLButtonElement>("download");
const comment = element<HTMLTextAreaElement>("comment");
const receipt = element("receipt");
const theme = element<HTMLSelectElement>("theme");
review.addEventListener("keydown", (event) => {
  if (event.key !== "Tab") return;
  const controls = [
    ...review.querySelectorAll<HTMLElement>(
      "button,textarea,a[href],select,input",
    ),
  ].filter(
    (control) =>
      !control.hasAttribute("disabled") && control.offsetParent !== null,
  );
  const first = controls[0];
  const last = controls[controls.length - 1];
  if (event.shiftKey && document.activeElement === first) {
    event.preventDefault();
    last?.focus();
  } else if (!event.shiftKey && document.activeElement === last) {
    event.preventDefault();
    first?.focus();
  }
});
const system = matchMedia("(prefers-color-scheme: dark)");
const session = crypto.randomUUID();
let port: MessagePort;
let pending = "";
let ready = false;
let timer: ReturnType<typeof setTimeout>;
let saving = false;
let saved = false;
let snapshot: unknown;
let frozenBody = "";
let key = "";
let capability = "";
let artifactId = "portable";
let buildHash = "";
let verify: ((value: unknown) => boolean) | undefined;
function send(value: Record<string, unknown>): void {
  port?.postMessage({ ...value, version: 1, session });
}
function applyTheme(): void {
  const value =
    theme.value === "system"
      ? system.matches
        ? "dark"
        : "light"
      : theme.value;
  document.documentElement.dataset.theme = value;
  send({ type: "theme", value });
}
theme.onchange = applyTheme;
system.onchange = applyTheme;
applyTheme();
function syncActions(): void {
  share.disabled = !ready;
  share.setAttribute("aria-disabled", String(!ready || Boolean(pending)));
  submit.disabled = Boolean(pending) || saved;
  submit.setAttribute("aria-disabled", String(submit.disabled || saving));
  download.disabled = Boolean(pending) || saving;
  // Refresh stays focusable while its response is pending.
  refresh.setAttribute("aria-disabled", String(Boolean(pending) || saving));
}
function finishRequest(message = ""): void {
  clearTimeout(timer);
  pending = "";
  syncActions();
  (review.open ? receipt : notice).textContent = message;
}
function requestSnapshot(): void {
  if (pending || saving) return;
  pending = crypto.randomUUID();
  syncActions();
  (review.open ? receipt : notice).textContent = "Requesting a snapshot…";
  send({ type: "snapshot", request: pending });
  timer = setTimeout(() => {
    finishRequest("Snapshot provider did not respond. Try again.");
  }, 5000);
}
share.onclick = requestSnapshot;
function closeReview(): void {
  // Invalidate late refresh and save responses before another review can open.
  key = "";
  saving = false;
  saved = false;
  comment.value = "";
  finishRequest();
  review.close();
  if (!share.disabled) share.focus();
}
review.addEventListener("cancel", (event) => {
  event.preventDefault();
  closeReview();
});
refresh.onclick = requestSnapshot;
element("cancel").onclick = closeReview;
element("close-link").onclick = () =>
  element<HTMLDialogElement>("navigation").close();
function body(): string {
  if (!frozenBody)
    frozenBody = JSON.stringify({ snapshot, comment: comment.value });
  return frozenBody;
}
download.onclick = () => {
  const blob = new Blob(
    [
      JSON.stringify(
        {
          artifact_id: artifactId,
          rendered_hash: buildHash,
          ...JSON.parse(
            frozenBody || JSON.stringify({ snapshot, comment: comment.value }),
          ),
        },
        null,
        2,
      ),
    ],
    { type: "application/json" },
  );
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = `${artifactId}-snapshot.json`;
  a.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
  if (!saved)
    receipt.textContent =
      "Snapshot download requested. Downloading does not send a response.";
};
submit.onclick = async () => {
  if (saving || saved || pending || !capability) return;
  const savingKey = key;
  saving = true;
  syncActions();
  comment.disabled = true;
  receipt.textContent = "Saving…";
  try {
    const response = await fetch("./api/submissions", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        Authorization: `Bearer ${capability}`,
        "Idempotency-Key": key,
      },
      body: body(),
    });
    const value = await response.json();
    if (!response.ok) throw Error(value.message || "Save failed");
    if (key !== savingKey) return;
    saved = true;
    receipt.textContent = `Saved for the agent · ${value.submission_id}`;
    if (document.activeElement === submit) element("cancel").focus();
  } catch (error) {
    if (key !== savingKey) return;
    receipt.textContent = `Not saved: ${String(error)}. Retry sends the same frozen copy, or download it.`;
  } finally {
    if (key === savingKey) {
      saving = false;
      syncActions();
    }
  }
};
function showError(message: string): void {
  ready = false;
  syncActions();
  status.textContent = "Error ·";
  notice.textContent = message;
  element("fallback").hidden = false;
}
async function start(): Promise<void> {
  const payload: Payload = await (await fetch("./document.json")).json();
  const meta = await (await fetch("./artifact.json")).json();
  artifactId = meta.id;
  buildHash = meta.rendered_hash;
  document.title = payload.descriptor.title;
  element("title").textContent = payload.descriptor.title;
  element("summary").textContent = payload.descriptor.summary;
  element("identity").textContent =
    `${artifactId} · ${meta.source_format} · runtime ${meta.toolchain_version}`;
  const checks =
    meta.browser_status === "passed"
      ? "passed"
      : meta.browser_status === "failed"
        ? "failed"
        : meta.browser_status === "running" && meta.id === "preview"
          ? "in progress"
          : "not run";
  element("checks").textContent =
    `Browser checks ${checks}. Reloading resets the inputs.`;
  if (checks !== "passed")
    element("warning").textContent = `Browser checks ${checks}.`;
  element("fallback").textContent = payload.descriptor.summary;
  // The session credential exists only in the URL fragment, never in frame data or exports.
  const fragment = new URLSearchParams(location.hash.slice(1));
  const candidate =
    fragment.get("session") ||
    sessionStorage.getItem(`explorable:${artifactId}`);
  history.replaceState(null, "", location.pathname);
  if (candidate && payload.schema) {
    const response = await fetch("./api/session", {
      headers: { Authorization: `Bearer ${candidate}` },
    });
    if (response.ok) {
      capability = candidate;
      sessionStorage.setItem(`explorable:${artifactId}`, candidate);
    }
  }
  if (payload.schema) {
    verify = validateSnapshot;
    share.hidden = false;
    share.textContent = capability ? "Review snapshot" : "Download snapshot";
    submit.hidden = !capability;
    if (!capability)
      element("review-help").textContent =
        "Review this copy before downloading. Nothing is sent to the agent.";
  }
  const readyTimer = setTimeout(() => {
    showError(
      "Document did not become ready. The summary below remains available.",
    );
  }, 10000);
  frame.onload = () => {
    const channel = new MessageChannel();
    port?.close();
    port = channel.port1;
    port.onmessage = (e) => {
      const data = e.data;
      if (
        data?.version !== 1 ||
        data?.session !== session ||
        typeof data.type !== "string"
      )
        return;
      if (data.type === "ready") {
        clearTimeout(readyTimer);
        status.textContent = "Ready ·";
        notice.textContent = "";
        ready = true;
        syncActions();
        element("fallback").hidden = true;
        applyTheme();
      } else if (
        data.type === "size" &&
        Number.isFinite(data.height) &&
        data.height >= 0 &&
        data.height <= 30000
      ) {
        frame.style.height = `${Math.max(300, data.height + 24)}px`;
      } else if (
        data.type === "snapshot" &&
        verify &&
        pending &&
        data.request === pending
      ) {
        const serialized = JSON.stringify(data.value);
        if (
          !serialized ||
          new TextEncoder().encode(serialized).length > 900000 ||
          !verify(data.value)
        ) {
          finishRequest(
            "Snapshot rejected: values do not match this revision's schema.",
          );
          return;
        }
        snapshot = JSON.parse(serialized);
        frozenBody = "";
        key = crypto.randomUUID();
        saved = false;
        const preview = element<HTMLTextAreaElement>("snapshot");
        preview.value = JSON.stringify(snapshot, null, 2);
        preview.rows = Math.max(3, preview.value.split("\n", 13).length);
        preview.scrollTop = 0;
        comment.disabled = false;
        receipt.textContent = "";
        finishRequest(
          review.open ? "Snapshot refreshed. Review the new values." : "",
        );
        if (!review.open) review.showModal();
        element("review-body").scrollTo(0, 0);
      } else if (data.type === "error" && typeof data.message === "string") {
        if (data.request && data.request !== pending) return;
        const message = `Document error: ${data.message.slice(0, 1000)}`;
        if (pending) finishRequest(message);
        if (!data.request) {
          clearTimeout(readyTimer);
          showError(message);
        }
      } else if (
        data.type === "link" &&
        typeof data.href === "string" &&
        data.href.length <= 2000 &&
        /^https?:\/\//.test(data.href)
      ) {
        const link = element<HTMLAnchorElement>("link");
        link.href = data.href;
        link.textContent = data.href;
        const dialog = element<HTMLDialogElement>("navigation");
        if (!dialog.open) dialog.showModal();
      }
    };
    frame.contentWindow?.postMessage(
      { type: "init", version: 1, session },
      "*",
      [channel.port2],
    );
  };
  frame.srcdoc = payload.html;
}
start().catch((error) => {
  showError(`Unable to open document: ${String(error)}`);
});
