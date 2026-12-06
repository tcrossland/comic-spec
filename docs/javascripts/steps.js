// ← and → step to the strip or character before or after this one, as the links at the foot of its page do
// (`scripts/site_pages.py` writes them). Keys with a modifier, and keys typed into a field such as the search, are
// left alone. A click on a strip replays it and moves the focus into the strip's own SVG document, so each strip's
// document gets the same listener. The script runs once per page load, so it relies on the site's instant navigation
// staying off: with it on, strips on later pages would never get the listener.
const step = (event) => {
  if (event.defaultPrevented || event.altKey || event.ctrlKey || event.metaKey || event.shiftKey) return;
  const target = event.target;
  // Inside a strip the target belongs to the SVG document's own window, so it is never an HTMLElement here; an SVG
  // strip has no fields to type into, so nothing there needs this check.
  if (target instanceof HTMLElement && (target.isContentEditable || /^(INPUT|TEXTAREA|SELECT)$/.test(target.tagName))) {
    return;
  }
  const rel = { ArrowLeft: "prev", ArrowRight: "next" }[event.key];
  const link = rel && document.querySelector(`.steps a[rel="${rel}"]`);
  if (!link) return;
  event.preventDefault();
  window.location.href = link.href;
};

const heard = new WeakSet();
const listen = (doc) => {
  if (doc && !heard.has(doc)) {
    heard.add(doc);
    doc.addEventListener("keydown", step);
  }
};

listen(document);
for (const strip of document.querySelectorAll("object")) {
  strip.addEventListener("load", () => listen(strip.contentDocument));
  if (strip.contentDocument?.readyState === "complete") listen(strip.contentDocument);
}
