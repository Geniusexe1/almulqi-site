"""Emit index.html from assets/media.json.

    python3 tools/gen_index.py

Every photograph needs a <picture> with three formats, up to three widths, and
an object-position aimed at the faces in it. Hand-writing forty of those is how
wrong srcset attributes and cropped-off heads get shipped. The OUTPUT is plain
HTML with no build step; re-running overwrites index.html.
"""
import json, os, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
M = json.load(open(os.path.join(ROOT, 'assets', 'media.json'), encoding='utf-8'))
C = json.load(open(os.path.join(ROOT, 'tools', 'content.json'), encoding='utf-8'))


def T(path):
    """Prose from tools/content.json. Edit it there, or run tools/edit.py."""
    node = C
    for key in path.split('.'):
        node = node[key]
    return node


def fill(html):
    """Replace @@dotted.path@@ with prose, and @@path|tag@@ with a wrapped list.

    Runs last, so a token can sit anywhere in a %-formatted template without
    needing a slot in its argument tuple.
    """
    def one(m):
        value = T(m.group(1))
        tag = m.group(2)
        if tag:
            pad = '\n' + ' ' * 12
            return pad.join('<%s>%s</%s>' % (tag, v, tag) for v in value)
        return value
    html = re.sub(r'@@([A-Za-z0-9_.]+)(?:\|(\w+))?@@', one, html)
    # an empty suffix leaves a stray space before the closing tag
    return html.replace('</strong> </p>', '</strong></p>')


def esc(s):
    return (s or '').replace('"', '&quot;')


def obj_pos(e):
    """Where a cover-crop should aim. derive.py finds the faces; without one it
    falls back slightly above centre, where subjects usually sit."""
    p = e.get('pos') or [50, 42]
    return 'object-position:%d%% %d%%' % (p[0], p[1])


def pic(name, sizes, cls='', lazy=True, ratio=None, extra=''):
    e = M[name]
    ws = e['widths']
    def ss(ext):
        return ', '.join('assets/img/%s-%d.%s %dw' % (name, w, ext, w) for w in ws)
    mid = ws[min(1, len(ws) - 1)]
    style = 'background-color:%s' % e['avg']
    if ratio:
        style += ';aspect-ratio:%s' % ratio
    return (
        '<span class="shot %s" style="%s"%s>\n'
        '        <picture>\n'
        '          <source type="image/avif" srcset="%s" sizes="%s">\n'
        '          <source type="image/webp" srcset="%s" sizes="%s">\n'
        '          <img src="assets/img/%s-%d.jpg" srcset="%s" sizes="%s"\n'
        '               width="%d" height="%d" alt="%s"%s decoding="async" style="%s">\n'
        '        </picture>\n'
        '      </span>' % (
            cls, style, extra, ss('avif'), sizes, ss('webp'), sizes,
            name, mid, ss('jpg'), sizes, e['w'], e['h'], esc(e['alt']),
            ' loading="lazy"' if lazy else '', obj_pos(e))
    )


def hero_img(name):
    e = M[name]
    ws = e['widths']
    def ss(ext):
        return ', '.join('assets/img/%s-%d.%s %dw' % (name, w, ext, w) for w in ws)
    return (
        '<picture>\n'
        '            <source type="image/avif" srcset="%s" sizes="100vw">\n'
        '            <source type="image/webp" srcset="%s" sizes="100vw">\n'
        '            <img src="assets/img/%s-%d.jpg" srcset="%s" sizes="100vw"\n'
        '                 width="%d" height="%d" alt="%s" fetchpriority="high"\n'
        '                 decoding="async" style="%s">\n'
        '          </picture>' % (
            ss('avif'), ss('webp'), name, ws[-1], ss('jpg'),
            e['w'], e['h'], esc(e['alt']), obj_pos(e))
    )


def poster(name, cls='', extra='', ratio=None):
    """A video's poster frame used as a still."""
    e = M[name]
    style = 'background-color:%s' % e['avg']
    if ratio:
        style += ';aspect-ratio:%s' % ratio
    return ('<span class="shot %s" style="%s"%s>\n'
            '          <img src="assets/video/%s-poster.jpg" width="%d" height="%d"\n'
            '               alt="%s" loading="lazy" decoding="async" style="%s">\n'
            '        </span>' % (cls, style, extra, name, e['w'], e['h'],
                                 esc(e['alt']), obj_pos(e)))


def cluster_item(name, cls):
    if name.startswith('yt:'):
        vid = name[3:]
        inner = ('<span class="shot yt">\n'
                 '                <iframe src="https://www.youtube-nocookie.com/embed/%s" title="%s"\n'
                 '                        loading="lazy" allowfullscreen\n'
                 '                        allow="accelerometer; encrypted-media; gyroscope; picture-in-picture"></iframe>\n'
                 '              </span>' % (vid, esc(cap)))
        return ('<figure class="now-tile" style="--a:%.4f">\n'
                '              %s\n'
                '              <figcaption>%s</figcaption>\n'
                '            </figure>' % (16 / 9, inner, cap))
    e = M[name]
    if e['kind'] == 'video':
        return poster(name, cls)
    if e['kind'] == 'render':
        return ('<span class="shot %s" style="background-color:#dfe2d8">\n'
                '          <img src="assets/img/%s.png" width="%d" height="%d"\n'
                '               alt="%s" loading="lazy" decoding="async"\n'
                '               style="object-fit:contain;padding:6%%">\n'
                '        </span>' % (cls, name, e['w'], e['h'], esc(e['alt'])))
    return pic(name, '(max-width:900px) 90vw, 42vw', cls)


def any_shot(name, sizes, cls='', ratio=None, extra=''):
    return (poster(name, cls, extra, ratio) if M[name]['kind'] == 'video'
            else pic(name, sizes, cls, ratio=ratio, extra=extra))


STOPS_CHRONOLOGICAL = [
    dict(id='riyadh', place=T('journey.riyadh.place'), when=T('journey.riyadh.when'),
         country=T('journey.riyadh.country'), lede=T('journey.riyadh.lede'),
         facts=T('journey.riyadh.facts'),
         bg='saudi-podium', wipe='top', dark='bottom', side='bottom',
         shots=['saudi-graduation', 'saudi-stage', 'saudi-pcbuild-1', 'saudi-img-0947']),
    dict(id='ankara', place=T('journey.ankara.place'), when=T('journey.ankara.when'),
         country=T('journey.ankara.country'), lede=T('journey.ankara.lede'),
         facts=T('journey.ankara.facts'),
         bg='ankara-snow', wipe='left', dark='right', side='right',
         shots=['ankara-lecture', 'ankara-f1', 'ankara-img-5856', 'ankara']),
    dict(id='daejeon', place='Daejeon', when='Feb 2025 &mdash;', country='South Korea',
         bg='korea-blossom', wipe='right', dark='left', side='left',
         lede='KAIST, a double degree, and the point where the projects got serious.',
         facts=['Mechanical + Electrical Engineering, expected Feb 2029',
                'Micro-Robotics club since March 2025',
                'Project lead on ROBONEXUS &mdash; &#8361;6,000,000 secured',
                'KAIST Ambassador &mdash; presented KAIST back home in Saudi Arabia',
                'Robotics research intern at the FAIR Lab since August 2026'],
         shots=['kaist-ambassador', 'car-bench', 'life-bike', 'life-statue']),
]

# Daejeon is deliberately absent: everything it said - KAIST, the club, the
# funding, the lab - is in Currently at the top of the page, and saying it
# twice made the journey read as filler. What is left is the part that
# appears nowhere else, reverse-chronological, at the foot of the page.
STOPS = list(reversed(STOPS_CHRONOLOGICAL[:2]))

ROBONEXUS = dict(
    href='projects/robonexus.html', title=T('work.robonexus.title'), role=T('work.robonexus.role'), now=True,
    text=T('work.robonexus.text'),
    dims=[('&#8361;6,000,000', 'funding secured'), ('0.940', 'detector mAP@50'), ('9.51', 'kg, aluminium')],
    cluster=[('robot-iso', 'c1'), ('robonexus-unity', 'c2'), ('robonexus-sim', 'c3')])

CARICATURE = dict(
    href='projects/caricature-robot.html', title=T('work.caricature.title'), role=T('work.caricature.role'),
    text=T('work.caricature.text'),
    dims=[('3', 'axes: X, Y, pen up/down'), ('Dijkstra', 'stroke ordering'), ('ESP32', 'G-code over Wi-Fi')],
    cluster=[('caricature-output', 'c1'), ('caricature-drawing', 'c2'), ('caricature-portrait', 'c3')])

DRONE = dict(
    href='projects/autonomous-drone.html', title=T('work.drone.title'), role=T('work.drone.role'),
    text=T('work.drone.text'),
    dims=[('6', 'gates, 3 decision pairs'), ('0.70', 'm cruise altitude'), ('13', 'm of drift, fixed')],
    cluster=[('drone-hardware', 'c1'), ('drone-course', 'c2'), ('drone-reprojection', 'c3')])

CAR = dict(
    href='projects/racing-car.html', title=T('work.car.title'), role=T('work.car.role'),
    text=T('work.car.text'),
    dims=[('2', 'controllers, one handoff'), ('CNN', 'line following, PyTorch'), ('PID', 'wall keeping, ultrasound')],
    cluster=[('car-bench', 'c1'), ('car-racing', 'c2'), ('car-line', 'c3')])

# ROBONEXUS first: it is the one still running.
BUNDLES = [DRONE, CAR, CARICATURE]

# Long enough that both rows still overflow a wide screen; a short row
# parks with empty space at one end and looks broken.
MONTAGE_A = ['hero-snow', 'saudi-graduation', 'korea-summit', 'life-statue',
             'life-img-0910', 'caricature-portrait', 'shot-img-1245',
             'strip-stage', 'strip-aquarium', 'strip-blossom-sun', 'strip-cinema',
             'strip-boardwalk', 'strip-stairs', 'strip-snow-light']
MONTAGE_B = ['saudi-stage', 'life-bike', 'ankara-lecture', 'shot-img-0188',
             'saudi-street', 'shot-img-1493', 'life-beach',
             'strip-palace', 'strip-tower', 'strip-bridge', 'strip-hanbok',
             'strip-ginkgo', 'strip-cat']

LIFE = ['life-friends-meal', 'life-flatbread', 'life-kitchen', 'life-dinner',
        'life-cinnamon', 'life-bike', 'life-img-0910', 'life-beach',
        'life-table', 'life-buns', 'life-statue', 'life-dsc-0617']

HEAD = '''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Abdullah Al Mulqi &mdash; Robotics Engineer</title>
<meta name="description" content="Robotics engineer at KAIST, double degree in mechanical and electrical engineering. Autonomous drones, mobile robots, perception and navigation. Research intern at the FAIR Lab.">
<link rel="canonical" href="https://almulqi.com/">
<meta property="og:type" content="website">
<meta property="og:url" content="https://almulqi.com/">
<meta property="og:title" content="Abdullah Al Mulqi - Robotics Engineer">
<meta property="og:description" content="Autonomous drones, mobile robots, and the software that makes them work. Riyadh to Ankara to Daejeon.">
<meta property="og:image" content="https://almulqi.com/assets/img/hero-talk-1920.jpg">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="data:image/svg+xml,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 16 16'><rect width='16' height='16' fill='%23eceee6'/><path d='M3 13V3h10' fill='none' stroke='%230e110c' stroke-width='1.6'/><circle cx='11' cy='11' r='2' fill='%237a4b0d'/></svg>">
<link rel="preload" as="image" href="assets/img/hero-talk-1920.avif" type="image/avif" fetchpriority="high">
<link rel="stylesheet" href="assets/css/site.css">
<link rel="stylesheet" href="assets/css/acts.css">
<script>
/* Add js before first paint so animated content never flashes in and then
   collapses. The timer is a failsafe: if site.js never runs (blocked, 404,
   parse error) it strips the class again so the page is readable rather than
   invisible. */
(function(d){d.className+=' js';setTimeout(function(){
  if(d.className.indexOf('js-ready')<0){d.classList.remove('js');}
},2500);})(document.documentElement);
</script>
<script type="application/ld+json">
{"@context":"https://schema.org","@type":"Person","name":"Abdullah Al Mulqi",
 "url":"https://almulqi.com/","jobTitle":"Robotics Engineer",
 "alumniOf":[{"@type":"CollegeOrUniversity","name":"Korea Advanced Institute of Science and Technology (KAIST)"},
             {"@type":"CollegeOrUniversity","name":"Middle East Technical University"}],
 "knowsAbout":["Robotics","Autonomous drones","ROS","Computer vision","SLAM","Control systems"]}
</script>
</head>
<body>

<a class="skip" href="#main">Skip to content</a>
<div class="progress" aria-hidden="true"></div>

<header class="site-header">
  <div class="wrap">
    <a class="wordmark" href="/">
      Abdullah Al Mulqi
    </a>
    <nav class="site-nav" aria-label="Sections">
      <a href="#now" class="nav-keep">Now</a>
      <a href="#done" class="nav-keep">Projects</a>
      <a href="#skills">Skills</a>
      <a href="#journey">Journey</a>
      <a href="#contact" class="nav-keep">Contact</a>
      <a href="assets/cv/abdullah-al-mulqi-cv.pdf" class="nav-cv nav-keep" download>CV</a>
    </nav>
  </div>
</header>

<main id="main">'''

TAIL = '''
</main>

<footer class="site-footer">
  <div class="wrap">
    <span>Abdullah Al Mulqi &mdash; Daejeon, Korea</span>
  </div>
</footer>

<script src="assets/js/site.js" defer></script>
</body>
</html>'''


# What each Currently entry shows, in content.json order. Media lives here, not
# in content.json, because it is markup rather than prose; the captions for it
# are prose, so they live in content.json in the same order.
NOW = [('robonexus', ['now-rbnx-drive', 'now-rbnx-gripper']),
       ('ee405',     ['now-ee405-full']),
       ('fair',      []),
       ('urc',       []),
       ('drust',     ['now-drust-pitch'])]

# The same layout for what is finished; text-only entries span the full width.
DONE = [('hackathon',  ['done-biped-sim', 'done-armwalker']),
        ('mechanical', ['done-bender']),
        ('relay',      ['yt:Zgy5C6R-VfY']),
        ('angel',      ['now-angel-push', 'now-angel-move', 'now-angel-cart'])]


def ratio(name):
    """Width/height of a Currently tile; YouTube embeds are 16:9."""
    if name.startswith('yt:'):
        return 16 / 9
    return M[name]['w'] / M[name]['h']


def now_tile(name, cap):
    """One captioned tile in a Currently media row. Each tile grows by its own
    aspect ratio, so every tile in a row is the same height and nothing crops."""
    if name.startswith('yt:'):
        vid = name[3:]
        inner = ('<span class="shot yt">\n'
                 '                <iframe src="https://www.youtube-nocookie.com/embed/%s" title="%s"\n'
                 '                        loading="lazy" allowfullscreen\n'
                 '                        allow="accelerometer; encrypted-media; gyroscope; picture-in-picture"></iframe>\n'
                 '              </span>' % (vid, esc(cap)))
        return ('<figure class="now-tile" style="--a:%.4f">\n'
                '              %s\n'
                '              <figcaption>%s</figcaption>\n'
                '            </figure>' % (16 / 9, inner, cap))
    e = M[name]
    if e['kind'] == 'video':
        inner = ('<span class="shot" style="background-color:%s">\n'
                 '                <video src="assets/video/%s.mp4" poster="assets/video/%s-poster.jpg"\n'
                 '                       width="%d" height="%d" muted loop playsinline preload="none"\n'
                 '                       aria-label="%s"></video>\n'
                 '              </span>' % (e['avg'], name, name, e['w'], e['h'], esc(e['alt'])))
    else:
        inner = pic(name, '(max-width:900px) 45vw, 24vw')
    return ('<figure class="now-tile" style="--a:%.4f">\n'
            '              %s\n'
            '              <figcaption>%s</figcaption>\n'
            '            </figure>' % (e['w'] / e['h'], inner, cap))


def now_html(items=None, sec='now'):
    out = []
    for key, media in (NOW if items is None else items):
        k = '%s.%s.' % (sec, key)
        status = ('\n            <p class="now-status"><span class="pulse" aria-hidden="true"></span>@@%sstatus@@</p>' % k
                  if T(k + 'status') else '')
        nxt = ('\n            <p class="now-next"><span>Next</span> @@%snext@@</p>' % k
               if T(k + 'next') else '')
        # a drawing title block: true facts in labelled cells, for skimming
        specs = '\n              '.join(
            '<div><dt>%s</dt><dd>%s</dd></div>' % tuple(s.split('|', 1))
            for s in T(k + 'specs'))
        caps = T(k + 'captions')
        tiles = '\n            '.join(now_tile(n, caps[i] if i < len(caps) else '')
                                      for i, n in enumerate(media))
        # the row's total aspect ratio caps its width, so a row of tall
        # portrait clips does not grow taller than a row of wide ones
        sa = sum(ratio(n) for n in media)
        media_div = ('\n          <div class="now-media" style="--sa:%.4f">\n            %s\n          </div>' % (sa, tiles)) if media else ''
        cls = 'now-item reveal' + ('' if media else ' text-only')
        out.append(
            '<article class="{cls}" aria-labelledby="{sec}-{key}">\n'
            '          <div class="now-text">\n'
            '            <div class="now-head">\n'
            '              <h3 class="now-title" id="{sec}-{key}">@@{k}title@@</h3>\n'
            '              <span class="bundle-role">@@{k}role@@</span>\n'
            '            </div>{status}\n'
            '            <p class="now-lead">@@{k}summary@@</p>\n'
            '            <p class="now-body">@@{k}body@@</p>{nxt}\n'
            '            <dl class="title-block">\n'
            '              {specs}\n'
            '            </dl>\n'
            '          </div>{media_div}\n'
            '        </article>'.format(key=key, k=k, status=status, nxt=nxt,
                                       specs=specs, media_div=media_div, cls=cls, sec=sec))
    return '\n        '.join(out)


def bundle_html(b):
    cl = '\n        '.join(cluster_item(n, c) for n, c in b['cluster'])
    live = ('<span class="bundle-now">Currently</span>' if b.get('now') else '')
    return '''<a class="bundle reveal" href="%s">
        <div>
          <div class="project-head">
            <h3 class="bundle-title">%s</h3>
            <span class="bundle-role">%s</span>%s
          </div>
          <p>%s</p>
          <span class="more">Read the case study</span>
        </div>
        <div class="cluster">
        %s
        </div>
      </a>''' % (b['href'], b['title'], b['role'], live, b['text'], cl)


def main():
    out = [HEAD]
    A = out.append

    # ------------------------------------------------------------------ act 1
    A('''
  <!-- ============ ACT 1 - HERO ============ -->
  <section class="act-hero" id="top" data-scrub="pin" aria-label="Introduction">
    <div class="hero-pin">
      <div class="hero-shot hero-shot--a">
        %s
      </div>
      <div class="hero-shot hero-shot--b">
        %s
      </div>
      <div class="hero-scrim"></div>
      <h1 class="hero-name"><span>ABDULLAH</span></h1>
      <div class="hero-foot">
        <div>
          <h2>@@hero.surname@@</h2>
          <p class="hero-where">@@hero.where@@</p>
          <p>@@hero.role@@</p>
        </div>
        <div class="right"><span class="scroll-cue">Scroll</span></div>
      </div>
    </div>
  </section>''' % (hero_img('hero-talk'), hero_img('hero-snow')))

    # ------------------------------------------------------------------ act 2
    rows = []
    for cls, names in (('a', MONTAGE_A), ('b', MONTAGE_B)):
        shots = '\n        '.join(
            any_shot(n, '(max-width:700px) 45vw, 24vw',
                     'wide' if M[n]['w'] > M[n]['h'] else '')
            for n in names)
        # the same set twice: the track loops by exactly one copy, so the seam
        # never shows and the row cannot run out on a wide screen
        rows.append(
            '<div class="montage-row montage-row--%s">\n'
            '      <div class="montage-track">\n        %s\n      </div>\n'
            '      <div class="montage-track" aria-hidden="true">\n        %s\n      </div>\n'
            '    </div>' % (cls, shots, shots))
    A('''
  <!-- ============ ACT 2 - MONTAGE ============ -->
  <section class="act-montage" data-scrub aria-label="Photographs">
    %s
  </section>''' % '\n    '.join(rows))

    # ------------------------------------------------------------------ act 3
    bgs, shades, stages, dots = [], [], [], []
    for i, st in enumerate(STOPS):
        bgs.append(any_shot(st['bg'], '100vw',
                            extra=' data-i="%d" data-wipe="%s"' % (i, st['wipe'])))
        shades.append('<div class="j-shade" data-i="%d" data-dark="%s"></div>'
                      % (i, st['dark']))
        dots.append('<span class="dot" style="top:%d%%"></span>'
                    % (0 if len(STOPS) < 2 else round(i * 100 / (len(STOPS) - 1))))
        shots = '\n            '.join(
            any_shot(n, '(max-width:900px) 30vw, 10vw', ratio='3/4') for n in st['shots'])
        facts = '\n              '.join('<li>%s</li>' % f for f in st['facts'])
        stages.append('''<article class="j-stage" data-i="%d" data-side="%s" id="stop-%s">
          <p class="j-meta">%s &middot; %s</p>
          <h3 class="j-city"><span><b>%s</b></span></h3>
          <div class="j-panel">
            <p>%s</p>
            <ul class="j-facts">
              %s
            </ul>
            <div class="j-shots">
            %s
            </div>
          </div>
        </article>''' % (i, st['side'], st['id'], st['when'], st['country'],
                        st['place'], st['lede'], facts, shots))

    A('''
  <!-- ============ ACT 3 - THE JOURNEY ============ -->
  <section class="act-journey" id="journey" data-scrub="pin" data-stage="0"
           aria-labelledby="journey-h">
    <h2 id="journey-h" class="visually-hidden">@@journey.heading@@</h2>
    <div class="journey-pin">
      <div class="j-bg" aria-hidden="true">
        %s
      </div>
      %s
      <div class="j-stages">
        %s
      </div>
      <div class="j-dots" aria-hidden="true">
        %s
        <span class="j-blob"></span>
      </div>
    </div>
  </section>''' % ('\n        '.join(bgs), '\n      '.join(shades),
                  '\n        '.join(stages), '\n        '.join(dots)))

    # ------------------------------------------------------------------ act 4
    A('''
  <!-- ============ ACT 4 - THE WORK ============ -->
  <section class="section act-work" id="work" aria-labelledby="work-h">
    <div class="wrap">
      <div class="section-head reveal">
        <h2 id="work-h">@@work.heading@@</h2>
        <span class="ref">@@work.ref@@</span>
      </div>
      <div class="bundles">
      %s
      </div>
    </div>
  </section>''' % '\n      '.join(bundle_html(b) for b in BUNDLES))

    # ------------------------------------------------------------------ act 5
    life = '\n      '.join(pic(n, '(max-width:700px) 46vw, 22vw', ratio='4/3') for n in LIFE)

    A('''
  <!-- ============ ACT 5 - DOSSIER ============ -->
  <section class="section act-dossier" id="now" aria-labelledby="now-h">
    <div class="wrap">
      <div class="section-head reveal">
        <h2 id="now-h"><span class="pulse" aria-hidden="true"></span>@@now.heading@@</h2>
        <span class="ref">@@now.ref@@</span>
      </div>
      <div class="now-list">
        %s
      </div>
      <ul class="now-facts reveal">
        @@now.facts|li@@
      </ul>
    </div>
  </section>

  <section class="section act-dossier" id="done" aria-labelledby="done-h">
    <div class="wrap">
      <div class="section-head reveal">
        <h2 id="done-h">@@done.heading@@</h2>
        <span class="ref">@@done.ref@@</span>
      </div>
      <div class="now-list">
        %s
      </div>
    </div>
  </section>

  <section class="section" id="skills" aria-labelledby="skills-h">
    <div class="wrap">
      <div class="section-head reveal">
        <h2 id="skills-h">What I work with</h2>
        <span class="ref">@@skills.ref@@</span>
      </div>
      <div class="skills">
        <div class="skill reveal"><h3>Robotics &amp; autonomy</h3><ul>
          <li>ROS 1</li><li>ROS 2</li><li>Gazebo</li><li>URDF / xacro</li><li>SLAM</li>
          <li>Visual-inertial odometry (OpenVINS)</li><li>EKF sensor fusion</li><li>Nav2 (MPPI, A*)</li><li>PID control</li><li>TF</li>
          <li>Forward / inverse kinematics</li><li>Imitation learning</li><li>Mesh networking (Rajant)</li>
          <li>LiDAR-inertial odometry (FAST-LIO2, COIN-LIO)</li><li>Signal-strength (RSSI) modelling</li><li>Motion planning</li><li>Camera&ndash;LiDAR fusion (EKF)</li><li>Voice-commanded missions</li></ul></div>
        <div class="skill reveal"><h3>Perception &amp; ML</h3><ul>
          <li>PyTorch</li><li>YOLO</li><li>OpenCV</li><li>Stereo depth</li><li>AprilTag</li><li>ArUco</li><li>Camera–IMU calibration (Kalibr)</li>
          <li>Synthetic data (Unity Perception)</li><li>ONNX</li><li>TensorRT</li><li>Pose estimation (YOLO)</li>
          <li>LLM &amp; VLM task planning</li><li>LLM fine-tuning (Qwen3 4B)</li><li>Gaussian processes (online training)</li></ul></div>
        <div class="skill reveal"><h3>Programming</h3><ul>
          <li>Python</li><li>C</li><li>Bash</li><li>NumPy</li><li>Pandas</li><li>React</li></ul></div>
        <div class="skill reveal"><h3>Hardware</h3><ul>
          <li>Jetson Orin</li><li>Raspberry Pi 5</li><li>Hailo-8 AI HAT</li><li>ESP32</li><li>Arduino</li>
          <li>RealSense depth cameras</li><li>Stepper &amp; servo drive</li><li>PX4 / MAVROS</li><li>Angel Robotics PHACT actuators</li></ul></div>
        <div class="skill reveal"><h3>Design &amp; tooling</h3><ul>
          <li>SolidWorks</li><li>Fusion 360</li><li>Linux</li><li>Docker</li><li>Git</li><li>Unity</li></ul></div>
        <div class="skill reveal"><h3>Fabrication</h3><ul>
          <li>CNC machining</li><li>Lathe</li><li>Milling</li><li>Drilling</li><li>3D printing</li><li>Assembly &amp; wiring</li></ul></div>
        <div class="skill reveal"><h3>Also</h3><ul>
          <li>Networking</li><li>Self-hosted servers</li><li>Video editing</li><li>PC building</li></ul></div>
      </div>
    </div>
  </section>

  <section class="section" id="personal" aria-labelledby="personal-h">
    <div class="wrap">
      <div class="section-head reveal">
        <h2 id="personal-h">@@personal.heading@@</h2>
        <span class="ref">@@personal.ref@@</span>
      </div>
      <div class="personal-copy reveal">
        @@personal.paragraphs|p@@
      </div>
      <div class="life-grid reveal">
      %s
      </div>
    </div>
  </section>

  <section class="section" id="contact" aria-labelledby="contact-h">
    <div class="wrap">
      <div class="section-head reveal">
        <h2 id="contact-h">@@contact.heading@@</h2>
        <span class="ref">@@contact.ref@@</span>
      </div>
      <div class="contact-grid">
        <div class="reveal">
          <p class="lede">@@contact.lede@@</p>
          <p style="margin-top:1.75rem">
            <a class="button" href="assets/cv/abdullah-al-mulqi-cv.pdf" download>Download CV
              <svg width="14" height="14" viewBox="0 0 14 14" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.5">
                <path d="M7 1v9M3.5 6.5 7 10l3.5-3.5M1.5 12.5h11"/></svg></a>
          </p>
        </div>
        <ul class="links reveal">
          <li><a href="#" data-email="belalabdullahmn|gmail.com">
            <span class="k">Email</span><span class="v">belalabdullahmn (at) gmail (dot) com</span></a></li>
          <li><a href="https://www.linkedin.com/in/abdullah-al-mulqi-b5307b195/" rel="me">
            <span class="k">LinkedIn</span><span class="v">Abdullah Al Mulqi</span></a></li>
          <li><a href="https://www.instagram.com/geniusexe0" rel="me">
            <span class="k">Instagram</span><span class="v">@geniusexe0</span></a></li>
        </ul>
      </div>
    </div>
  </section>''' % (now_html(), now_html(DONE, 'done'), life))

    A(TAIL)

    # out is [head, hero, montage, journey, work, dossier, tail]. Lift the
    # "Currently" block out of the dossier and rebuild in the order a reviewer
    # actually wants: what I am doing now, then the work, then the history.
    head, hero, montage, journey, work, dossier, tail = out
    skills_at = dossier.index('\n  <section class="section" id="skills"')
    personal_at = dossier.index('\n  <section class="section" id="personal"')
    now_block = dossier[:skills_at]
    skills = dossier[skills_at:personal_at]
    rest = dossier[personal_at:]
    # what I am doing, what I can do, what I built, then how I got here
    html = '\n'.join([head, hero, montage, now_block, work, skills, journey, rest, tail])
    html = fill(html)   # @@tokens@@ last, so %-formatting never sees them
    left = re.findall(r'@@[^@]+@@', html)
    assert not left, 'unresolved content tokens: %s' % left
    open(os.path.join(ROOT, 'index.html'), 'w', encoding='utf-8', newline='\n').write(html)
    print('wrote index.html  %.1f KB' % (len(html) / 1024))
    # cache-bust the CSS/JS links, or returning visitors pair new HTML with an
    # hour-old stylesheet
    import stamp
    stamp.main()


main()
