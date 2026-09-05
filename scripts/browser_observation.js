/* Read-only DOM collector. Evaluate collectBrowserObservation in the active page.
 * No browser launch, storage access, network requests, or interaction replay. */
function collectBrowserObservation() {
  const limit = 500;
  const text = value => String(value || '').replace(/\s+/g, ' ').trim().slice(0, 180);
  const round = value => Math.round(value * 100) / 100;
  const visible = element => {
    const style = getComputedStyle(element), rect = element.getBoundingClientRect();
    return style.display !== 'none' && style.visibility !== 'hidden' && rect.width > 0 && rect.height > 0;
  };
  const rows = selector => {
    const all = Array.from(document.querySelectorAll(selector)).filter(visible);
    return {total: all.length, truncated: all.length > limit, items: all.slice(0, limit).map(element => {
      const rect = element.getBoundingClientRect(), style = getComputedStyle(element);
      const labels = element.labels ? Array.from(element.labels).map(label => label.innerText).join(' ') : '';
      // Never read form values, editable content, hrefs, datasets or hidden text.
      const editable = element.matches('input,textarea,select,[contenteditable]') || element.closest('[contenteditable]');
      const name = element.getAttribute('aria-label') || labels || (editable ? '' : element.innerText);
      return {tag: element.tagName.toLowerCase(), role: element.getAttribute('role'), name: text(name),
        name_source: element.getAttribute('aria-label') ? 'aria-label' : labels ? 'label' : 'visible_text',
        box: {x: round(rect.x), y: round(rect.y), width: round(rect.width), height: round(rect.height)},
        style: {font_family: style.fontFamily, font_size: style.fontSize, font_weight: style.fontWeight,
          line_height: style.lineHeight, color: style.color, background: style.backgroundColor},
        disabled: element.disabled === true, pressed: element.getAttribute('aria-pressed'),
        expanded: element.getAttribute('aria-expanded')};
    })};
  };
  const timingAvailable = typeof performance !== 'undefined' && typeof performance.getEntriesByType === 'function';
  const navigation = timingAvailable ? performance.getEntriesByType('navigation')[0] : null;
  const paints = timingAvailable ? performance.getEntriesByType('paint') : [];
  const pageLocation = document.location;
  const width = typeof innerWidth === 'number' ? innerWidth : document.documentElement.clientWidth;
  const height = typeof innerHeight === 'number' ? innerHeight : document.documentElement.clientHeight;
  const measure = name => {const entry = paints.find(row => row.name === name);return entry ? round(entry.startTime) : null;};
  return {schema_version: '1.0', collector: 'scruffy-dom-observation', captured_at: new Date().toISOString(),
    // Excludes URL credentials, query and fragment; paths can still contain private identifiers.
    page: {origin: pageLocation ? pageLocation.origin : null, path: pageLocation ? pageLocation.pathname : null, title: document.title, language: document.documentElement.lang},
    viewport: {width, height, device_pixel_ratio: typeof devicePixelRatio === 'number' ? devicePixelRatio : null,
      reduced_motion: typeof matchMedia === 'function' ? matchMedia('(prefers-reduced-motion: reduce)').matches : null},
    layout: {document_width: document.documentElement.scrollWidth, horizontal_overflow: document.documentElement.scrollWidth > width},
    headings: rows('h1,h2,h3,h4,h5,h6'),
    controls: rows('button,a[href],input:not([type=hidden]),textarea,select,summary,[role=button],[role=tab]'),
    timing: {available: timingAvailable, navigation_type: navigation ? navigation.type : null,
      dom_content_loaded_ms: navigation && navigation.domContentLoadedEventEnd > 0 ? round(navigation.domContentLoadedEventEnd) : null,
      load_event_ms: navigation && navigation.loadEventEnd > 0 ? round(navigation.loadEventEnd) : null,
      first_paint_ms: measure('first-paint'), first_contentful_paint_ms: measure('first-contentful-paint')},
    limitations: ['DOM label candidates are not computed accessible names.',
      'Hidden, shadow-root and frame content is not inventoried; visible rows are capped at 500 per group.',
      'No form values, browser storage, cookies, request URLs or credentials are read.',
      'Page labels and paths may contain private information; review before sharing.',
      'Navigation/paint samples are not Core Web Vitals, a benchmark, or an accessibility verdict.',
      'Interaction, persistence, keyboard behavior and screenshots require separate host operations.']};
}
if (typeof module !== 'undefined') module.exports = {collectBrowserObservation};
