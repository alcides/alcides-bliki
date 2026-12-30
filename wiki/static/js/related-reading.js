/* Enhance ordinary article/topic links with a map of their real connections. */
(() => {
  document.querySelectorAll('[data-reading-map]').forEach((map) => {
    const svg = map.querySelector('.reading-map-lines');
    const nodes = new Map(Array.from(map.querySelectorAll('[data-reading-node]'))
      .map((node) => [node.dataset.readingNode, node]));
    const edges = [];

    nodes.forEach((node, target) => {
      (node.dataset.readingFrom || '').split(' ').filter(Boolean).forEach((source) => {
        if (!nodes.has(source)) return;
        const path = document.createElementNS('http://www.w3.org/2000/svg', 'path');
        svg.append(path);
        edges.push({ source, target, path });
      });
    });

    function draw() {
      if (!svg.getClientRects().length) return;
      const bounds = svg.getBoundingClientRect();
      edges.forEach(({ source, target, path }) => {
        const start = nodes.get(source).getBoundingClientRect();
        const end = nodes.get(target).getBoundingClientRect();
        const x1 = start.right - bounds.left;
        const y1 = start.top + start.height / 2 - bounds.top;
        const x2 = end.left - bounds.left;
        const y2 = end.top + end.height / 2 - bounds.top;
        const middle = (x1 + x2) / 2;
        path.setAttribute('d', `M ${x1} ${y1} C ${middle} ${y1}, ${middle} ${y2}, ${x2} ${y2}`);
      });
    }

    function highlight(id) {
      const active = new Set();
      if (id === 'current') {
        nodes.forEach((_, key) => active.add(key));
      } else if (id) {
        active.add('current');
        active.add(id);
        edges.forEach(({ source, target }) => {
          if (source === id) active.add(target);
          if (target === id) active.add(source);
        });
      }
      nodes.forEach((node, key) => node.classList.toggle('is-active', active.has(key)));
      edges.forEach(({ source, target, path }) => {
        path.classList.toggle('is-active', active.has(source) && active.has(target));
      });
    }

    let hovered = null;
    function updateHighlight() {
      const focused = document.activeElement.closest('[data-reading-node]');
      highlight(focused && map.contains(focused) ? focused.dataset.readingNode : hovered);
    }
    nodes.forEach((node, id) => {
      node.addEventListener('pointerenter', () => { hovered = id; updateHighlight(); });
      node.addEventListener('pointerleave', () => { hovered = null; updateHighlight(); });
    });
    map.addEventListener('focusin', updateHighlight);
    map.addEventListener('focusout', () => requestAnimationFrame(updateHighlight));

    // Reflow after font loading, zooming, or a container resize, without animation.
    if ('ResizeObserver' in window) {
      const observer = new ResizeObserver(draw);
      observer.observe(map);
      nodes.forEach((node) => observer.observe(node));
    } else {
      window.addEventListener('resize', draw);
    }
    if (document.fonts) document.fonts.ready.then(draw);
    draw();
  });
})();
