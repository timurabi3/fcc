'use strict';

const $ = selector => document.querySelector(selector);
const all = selector => [...document.querySelectorAll(selector)];
const reduced = matchMedia('(prefers-reduced-motion: reduce)');
function icon(button, name, label) {
  button.querySelector('use').setAttribute('href', 'assets/icons/ui.svg#' + name);
  button.setAttribute('aria-label', label);
  button.title = label;
}
function transition(element) {
  if (!reduced.matches) element.animate([
    {opacity: .3, transform: 'translateY(6px)'}, {opacity: 1, transform: 'none'}
  ], {duration: 320, easing: 'cubic-bezier(.18,.8,.2,1)'});
}

const toggle = $('#menu-toggle');
function menu(open) {
  $('#bar').classList.toggle('open', open);
  toggle.setAttribute('aria-expanded', open);
  toggle.setAttribute('aria-label', open ? 'Close navigation' : 'Open navigation');
}
toggle.onclick = () => menu(!$('#bar').classList.contains('open'));
document.addEventListener('click', event => {
  if (!toggle.contains(event.target) && $('#bar').classList.contains('open')) menu(false);
});
const links = all('nav a');
function highlight() {
  const section = links.findLast(link => $(link.hash).getBoundingClientRect().top <= innerHeight * .35);
  for (const link of links) {
    if (link === section && $('#download').getBoundingClientRect().top > innerHeight * .35) {
      link.setAttribute('aria-current', 'location');
    } else link.removeAttribute('aria-current');
  }
}
addEventListener('scroll', highlight, {passive: true});
addEventListener('resize', highlight);
highlight();
const entrances = new IntersectionObserver(entries => {
  for (const entry of entries) if (entry.isIntersecting) {
    entry.target.classList.add('fade-in');
    entrances.unobserve(entry.target);
  }
}, {rootMargin: '0px 0px -6%'});
all('.enter').forEach(section => entrances.observe(section));

// The four optimized recordings are delta frames with "keep" disposal.
// Replay from frame zero on a backwards seek. Keep just one decoded image.
const captions = {
  hacker: $('#caption').textContent,
  prompt: 'Add a rule to the system prompt, save it and preview the result.',
  parameters: 'Adjust temperature and set a limit on the length of the reply.',
  routing: 'Choose a local model for a Claude Code request and save the route.'
};
const stage = $('#stage');
const canvas = $('#movie');
const timeline = $('#timeline');
const play = $('#play');
const expand = $('#expand');
const tabs = all('[data-demo]');
const recovery = $('#recording-error');
const retry = $('#retry-recording');
const direct = $('#open-recording');
const ctx = canvas.getContext('2d');
const cache = new Map();
let active, clip, pixels, timer, lastTick;
let frame = -1, position = 0;
let visible = false, expanded = false, paused = reduced.matches;

async function readClip(name) {
  const response = await fetch('assets/demos/' + name + '.gif', {
    signal: AbortSignal.timeout?.(15000)
  });
  if (!response.ok) throw new Error('Recording unavailable');
  const reader = new window.FCCGifReader(new Uint8Array(await response.arrayBuffer()));
  let duration = 0;
  const ends = Array.from({length: reader.numFrames()}, (_, index) => {
    const info = reader.frameInfo(index);
    duration += Math.max(1, info.delay) * 10;
    return duration;
  });
  return {reader, ends, duration};
}
function time(ms) {
  return '0:' + String(Math.floor(ms / 1000)).padStart(2, '0');
}
function draw() {
  const target = clip.ends.findIndex(end => end > position);
  if (target < frame) {
    pixels.data.fill(0);
    frame = -1;
  }
  if (target !== frame) {
    while (frame < target) clip.reader.decodeAndBlitFrameRGBA(++frame, pixels.data);
    ctx.putImageData(pixels, 0, 0);
  }
  timeline.value = Math.round(position / clip.duration * 1000);
  timeline.style.setProperty('--progress', timeline.value / 10 + '%');
  timeline.setAttribute('aria-valuetext', time(position) + ' of ' + time(clip.duration));
  $('#elapsed').textContent = time(position);
}
function tick() {
  const now = performance.now();
  position = (position + now - lastTick) % clip.duration;
  lastTick = now;
  draw();
  timer = setTimeout(tick, Math.max(12, clip.ends[frame] - position));
}
function resume() {
  clearTimeout(timer);
  icon(play, paused ? 'play' : 'pause', paused ? 'Play demo' : 'Pause demo');
  if (clip && !paused && !document.hidden && (visible || expanded)) {
    lastTick = performance.now();
    tick();
  }
}
async function show(name) {
  if (active === name) return;
  active = name;
  recovery.hidden = true;
  $('.viewport').inert = false;
  direct.removeAttribute('href');
  clip = null;
  clearTimeout(timer);
  for (const tab of tabs) {
    const current = tab.dataset.demo === name;
    tab.setAttribute('aria-selected', current);
    tab.tabIndex = current ? 0 : -1;
  }
  $('#demo').setAttribute('aria-labelledby', 'tab-' + name);
  $('#demo').setAttribute('aria-busy', 'true');
  $('#caption').textContent = captions[name];
  timeline.disabled = true;
  try {
    if (!cache.has(name)) cache.set(name, readClip(name));
    const data = await cache.get(name);
    if (active !== name) return;
    clip = data;
    pixels = ctx.createImageData(clip.reader.width, clip.reader.height);
    position = 0;
    frame = -1;
    draw();
    $('#duration').textContent = time(clip.duration);
    $('#still').hidden = true;
    canvas.hidden = play.hidden = timeline.hidden = $('.time').hidden = false;
    timeline.disabled = false;
    transition(canvas);
    resume();
  } catch {
    cache.delete(name);
    if (active !== name) return;
    clip = null;
    active = null;
    $('#still').hidden = false;
    canvas.hidden = play.hidden = timeline.hidden = $('.time').hidden = true;
    direct.href = 'assets/demos/' + name + '.gif';
    $('.viewport').inert = true;
    recovery.hidden = false;
  }
  $('#demo').removeAttribute('aria-busy');
}
retry.onclick = () => {
  const selected = tabs.find(tab => tab.getAttribute('aria-selected') === 'true');
  selected.focus({preventScroll: true});
  show(selected.dataset.demo);
};
play.onclick = () => { paused = !paused; resume(); };
timeline.oninput = () => {
  if (!clip) return;
  position = Math.min(clip.duration - 1, clip.duration * timeline.value / 1000);
  draw();
  resume();
};
reduced.addEventListener('change', () => { paused = reduced.matches; resume(); });
document.addEventListener('visibilitychange', resume);
new IntersectionObserver(([entry]) => {
  visible = entry.isIntersecting;
  resume();
}).observe($('.viewport'));
tabs.forEach((tab, i) => {
  tab.onclick = () => show(tab.dataset.demo);
  tab.onkeydown = event => {
    const next = {ArrowRight: i+1, ArrowLeft: i-1, Home: 0, End: tabs.length-1}[event.key];
    if (next === undefined) return;
    event.preventDefault();
    const target = tabs[(next + tabs.length) % tabs.length];
    target.focus();
    target.click();
  };
});
all('[data-show]').forEach(link => link.onclick = () => show(link.dataset.show));
show('hacker');

function enlarge(open) {
  expanded = open;
  $('#tour').style.minHeight = open ? stage.offsetHeight + 'px' : '';
  document.body.classList.toggle('enlarged', open);
  all('.skip, #bar, main > :not(#tour), footer').forEach(node => node.inert = open);
  if (open) {
    stage.setAttribute('role', 'dialog');
    stage.setAttribute('aria-modal', 'true');
    stage.setAttribute('aria-label', 'FCC Studio product tour');
    // On phones, open on the settings pane. Visitors can pan to the project list.
    const viewport = $('.viewport');
    viewport.scrollLeft = viewport.scrollWidth - viewport.clientWidth;
  } else {
    ['role', 'aria-modal', 'aria-label'].forEach(attr => stage.removeAttribute(attr));
    $('.viewport').scrollLeft = 0;
  }
  icon(expand, open ? 'collapse' : 'expand', open ? 'Close expanded demo' : 'Expand demo');
  expand.focus({preventScroll: true});
  resume();
}
expand.onclick = () => enlarge(!expanded);
document.addEventListener('pointerdown', event => {
  if (expanded && !stage.contains(event.target)) enlarge(false);
});
document.addEventListener('keydown', event => {
  if (event.key === 'Escape') {
    if (expanded) enlarge(false);
    else if ($('#bar').classList.contains('open')) {
      menu(false);
      toggle.focus();
    }
  }
  if (event.key === 'Tab' && expanded) {
    const controls = all('#stage :is(button,input,a[href],[tabindex])')
      .filter(el => el.tabIndex >= 0 && !el.disabled && el.getClientRects().length);
    const first = controls[0];
    const last = controls[controls.length - 1];
    if (event.shiftKey && document.activeElement === first) {
      event.preventDefault(); last.focus();
    } else if (!event.shiftKey && document.activeElement === last) {
      event.preventDefault(); first.focus();
    }
  }
});

const roles = {
  hacker: [$('#role-desc').textContent, $('#sample').textContent],
  coder: [
    'Trace a bug, fix it and test the change.',
    'Our search results sometimes show the previous query. Reproduce the race with a failing test, then make the smallest fix and run the test again.'
  ],
  researcher: [
    'Compare approaches and check the evidence.',
    'Look at how we cache product prices. Compare two ways to keep them fresh, cite the relevant docs and list any assumptions about our traffic.'
  ],
  writer: [
    'Turn a set of changes into a clear release note.',
    'Read the commits since our last tag. Write a short release note for someone who uses the app every day. Lead with the change they’ll notice first.'
  ],
  user: [
    'Work with your own preferences for language and style.',
    'Walk me through this project in my usual style. Show me where requests come in, where they reach the database and which test covers that path.'
  ],
  raw: [
    'Keep the original client prompt and turn off global parameter overrides.',
    'Summarize the changes on this branch. Group them by file and tell me which parts of the patch still need tests.'
  ]
};
const copy = $('#copy');
let copyTimer;
function copyState(label = 'Copy', symbol = 'copy') {
  clearTimeout(copyTimer);
  icon(copy, symbol, label === 'Copy' ? 'Copy example prompt' : label);
  copy.querySelector('span').textContent = label;
}
const choices = all('[data-role]');
choices.forEach((choice, index) => {
  choice.onclick = () => {
    if (choice.getAttribute('aria-pressed') === 'true') return;
    choices.forEach(item => item.setAttribute('aria-pressed', item === choice));
    const key = choice.dataset.role;
    $('#role-index').textContent = '0' + (index + 1) + ' / 06';
    $('#role-name').textContent = choice.textContent.trim();
    $('#role-desc').textContent = roles[key][0];
    $('#sample').textContent = roles[key][1];
    $('#example').style.setProperty('--glow', key === 'hacker' ? 'var(--mint)' : 'var(--orange)');
    copyState();
    transition($('.term-body'));
  };
});
copy.onclick = async () => {
  const sample = $('#sample');
  try {
    await navigator.clipboard.writeText(sample.textContent);
    copyState('Copied', 'check');
  } catch {
    const range = document.createRange();
    range.selectNodeContents(sample);
    const selection = getSelection();
    selection.removeAllRanges();
    selection.addRange(range);
    copyState('Selected');
  }
  copyTimer = setTimeout(() => copyState(), 2000);
};

function platform(system) {
  all('[data-os]').forEach(button => button.setAttribute('aria-pressed', button.dataset.os === system));
  all('[data-guide]').forEach(guide => guide.hidden = guide.dataset.guide !== system);
}
if (/Win/.test(navigator.platform)) platform('win');
all('[data-os]').forEach(button => button.onclick = () => {
  platform(button.dataset.os);
  transition($('#steps'));
});
