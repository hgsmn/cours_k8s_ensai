"""Génère les schémas SVG du projet (assets/projet-*.svg).

Usage : python3 scripts/schemas_projet.py

Chaque SVG est autonome : il embarque son <style> avec des couleurs claires
par défaut (lisible ouvert seul, dans un IDE ou sur GitHub). Inséré en ligne
dans le site (pymdownx.snippets), il lit les variables CSS de la page
(--cours-*, --g-* de docs/stylesheets/extra.css) et suit donc le thème
clair / sombre de MkDocs Material.
"""
import re
import sys
from html import escape
from pathlib import Path

OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent / "assets"
OUT.mkdir(parents=True, exist_ok=True)

LOGOS = Path(__file__).resolve().parent / "logos"


def load_logo(name):
    """Renvoie (viewBox, contenu) d'un logo, ses formes passées en classes lg*.

    Simple Icons / Longhorn : une couleur -> lg (couleur du groupe).
    Chaos Mesh : trait -> lg, rond central -> lg-bg, pastilles -> lg-soft.
    """
    src = (LOGOS / f"{name}.svg").read_text()
    vb = re.search(r'viewBox="([^"]+)"', src).group(1)
    inner = re.search(r"<svg[^>]*>(.*)</svg>", src, re.S).group(1)
    inner = re.sub(r"<title>.*?</title>|<defs>.*?</defs>|<style>.*?</style>", "", inner, flags=re.S)
    if "cls-" in inner:
        inner = re.sub(r'class="cls-(\d+)"',
                       lambda m: 'class="%s"' % {"1": "lg", "2": "lg-bg"}.get(m.group(1), "lg-soft"), inner)
    else:
        inner = inner.replace("<path ", '<path class="lg" ')
    return vb, " ".join(inner.split())


MARKER_COLORS = ["neu", "acc", "cnpg", "obs", "argo", "long", "chaos", "ko", "ok"]

# Styles embarqués dans chaque SVG, limités à svg.sch. var(--x, défaut) :
# la valeur du site si le SVG est dans une page, sinon le défaut (thème clair).
STYLE = """
svg.sch {
  --s-ink: var(--md-typeset-color, #1f2933); --s-bg: var(--md-default-bg-color, #ffffff);
  --s-soft: var(--cours-soft, #f5f7fa); --s-line: var(--cours-line, #e4e7eb);
  --s-muted: var(--cours-muted, #616e7c); --s-acc: var(--cours-accent, #326ce5);
  --s-acc-soft: var(--cours-accent-soft, #eaf0fc);
  --s-ok: var(--g-ok, #1d7f55); --s-ko: var(--g-ko, #c0392b);
  font-family: var(--md-text-font-family, 'Source Sans 3', 'Segoe UI', Helvetica, Arial, sans-serif);
}
svg.sch .bg { fill: var(--s-soft); }
svg.sch text { fill: var(--s-ink); font-size: 13px; }
svg.sch .t { font-size: 15px; font-weight: 700; }
svg.sch .tb { font-weight: 600; }
svg.sch .m, svg.sch .ms, svg.sch .k { font-family: var(--md-code-font-family, 'JetBrains Mono', Consolas, monospace); }
svg.sch .m { font-size: 11px; }
svg.sch .ms { font-size: 10px; }
svg.sch .k { font-size: 10px; letter-spacing: 0.08em; fill: var(--s-muted); }
svg.sch .lb { font-size: 12.5px; font-weight: 600; }
svg.sch .mu { fill: var(--s-muted); }
svg.sch .cc, svg.sch .k.cc { fill: var(--c); }
svg.sch .inv { fill: var(--s-bg); }
svg.sch .lab { paint-order: stroke; stroke: var(--s-soft); stroke-width: 5px; stroke-linejoin: round; }
svg.sch .neu   { --c: var(--s-muted); --cs: var(--s-bg); }
svg.sch .acc   { --c: var(--s-acc); --cs: var(--s-acc-soft); }
svg.sch .cnpg  { --c: var(--g-cnpg, #2b6a9a);  --cs: var(--g-cnpg-soft, #e7f0f8); }
svg.sch .obs   { --c: var(--g-obs, #c2551d);   --cs: var(--g-obs-soft, #fcefe6); }
svg.sch .argo  { --c: var(--g-argo, #6d45b3);  --cs: var(--g-argo-soft, #f1ecfa); }
svg.sch .long  { --c: var(--g-long, #4a7a22);  --cs: var(--g-long-soft, #edf5e5); }
svg.sch .chaos { --c: var(--g-chaos, #b33040); --cs: var(--g-chaos-soft, #fbeaec); }
svg.sch .ok    { --c: var(--s-ok); --cs: var(--g-ok-soft, #e5f4ec); }
svg.sch .ko    { --c: var(--s-ko); --cs: var(--g-ko-soft, #fbe9e7); }
svg.sch .box   { fill: var(--s-bg); stroke: var(--c, var(--s-line)); stroke-width: 1.2; }
svg.sch .box.strong { stroke-width: 1.6; }
svg.sch .neu > .box, svg.sch .box.node { stroke: var(--s-line); stroke-width: 1.4; }
svg.sch .gz    { fill: var(--cs); stroke: var(--c); stroke-width: 1.4; }
svg.sch .solid { fill: var(--c); stroke: var(--c); stroke-width: 1.4; }
svg.sch .zone  { fill: none; stroke: var(--c); stroke-width: 1.4; stroke-dasharray: 7 5; }
svg.sch .dash  { stroke-dasharray: 5 4; }
svg.sch .ln    { fill: none; stroke: var(--c, var(--s-muted)); stroke-width: 1.6; }
svg.sch .srv   { stroke-width: 1.4; }
svg.sch .ah    { fill: var(--c, var(--s-muted)); stroke: none; }
svg.sch .num   { fill: var(--s-acc); }
svg.sch .numt  { fill: #ffffff; font-weight: 700; font-size: 12px; }
svg.sch .x     { fill: none; stroke: var(--s-ko); stroke-width: 3; stroke-linecap: round; }
svg.sch .v     { fill: none; stroke: var(--s-ok); stroke-width: 3; stroke-linecap: round; stroke-linejoin: round; }
svg.sch .down  { opacity: 0.4; }
svg.sch .lg { fill: var(--c); }
svg.sch .lg-bg { fill: var(--s-bg); }
svg.sch .lg-soft { fill: var(--cs); }
""".strip()


class Svg:
    def __init__(self, pid, w, h, label):
        self.pid, self.w, self.h, self.label = pid, w, h, label
        self.p = []

    # -- primitives -------------------------------------------------------
    def rect(self, x, y, w, h, cls="box", rx=8, extra=""):
        self.p.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" class="{cls}"{extra}/>')

    def text(self, x, y, s, cls="", anchor="start", extra=""):
        a = "" if anchor == "start" else f' text-anchor="{anchor}"'
        c = f' class="{cls}"' if cls else ""
        self.p.append(f'<text x="{x}" y="{y}"{a}{c}{extra}>{escape(s)}</text>')

    def kicker(self, x, y, s, anchor="start", g=""):
        self.text(x, y, s.upper(), f"k {g}".strip(), anchor)

    def path(self, d, g="neu", arrow=True, start=False, dash=False, extra=""):
        cls = f"ln {g}" + (" dash" if dash else "")
        m = f' marker-end="url(#{self.pid}-{g})"' if arrow else ""
        if start:
            m += f' marker-start="url(#{self.pid}-{g})"'
        self.p.append(f'<path d="{d}" class="{cls}"{m}{extra}/>')

    def line(self, x1, y1, x2, y2, **kw):
        self.path(f"M{x1} {y1}L{x2} {y2}", **kw)

    def lab(self, x, y, s, anchor="middle", g="", cls="m"):
        """Étiquette de flèche, avec un halo de la couleur du fond."""
        self.text(x, y, s, f"{cls} lab {g}".strip(), anchor)

    def g(self, cls, extra=""):
        self.p.append(f'<g class="{cls}"{extra}>')

    def end(self):
        self.p.append("</g>")

    def logo(self, name, x, y, size):
        """Logo monochrome (couleur du groupe courant), voir scripts/logos/."""
        vb, inner = load_logo(name)
        self.p.append(f'<svg x="{x}" y="{y}" width="{size}" height="{size}" viewBox="{vb}">{inner}</svg>')

    def cross(self, cx, cy, r=9):
        self.p.append(
            f'<path d="M{cx-r} {cy-r}L{cx+r} {cy+r}M{cx+r} {cy-r}L{cx-r} {cy+r}" class="x"/>')

    def check(self, cx, cy):
        self.p.append(f'<path d="M{cx-8} {cy}L{cx-2} {cy+6}L{cx+9} {cy-7}" class="v"/>')

    # -- composites -------------------------------------------------------
    def chip(self, x, y, w, label, g="", h=26, cls="box", tcls="", sub=None):
        if g:
            self.g(g)
        self.rect(x, y, w, h, cls, rx=6)
        if sub:
            self.text(x + w / 2, y + h / 2 - 3, label, tcls or "tb", "middle")
            self.text(x + w / 2, y + h / 2 + 12, sub, "m mu", "middle")
        else:
            self.text(x + w / 2, y + h / 2 + 4.5, label, tcls, "middle")
        if g:
            self.end()

    def card(self, x, y, w, h, kick, title, mono=None, g="neu", cls="gz", anchor="start"):
        """Bloc avec petit libellé, titre et ligne monospace."""
        self.g(g)
        self.rect(x, y, w, h, cls, rx=10)
        tx = x + 16 if anchor == "start" else x + w / 2
        yy = y + 22
        if kick:
            self.kicker(tx, yy, kick, anchor)
            yy += 21
        self.text(tx, yy, title, "t", anchor)
        if mono:
            for i, m in enumerate(mono if isinstance(mono, list) else [mono]):
                self.text(tx, yy + 19 + 16 * i, m, "m mu", anchor)
        self.end()

    def save(self, name):
        defs = "".join(
            f'<marker id="{self.pid}-{c}" class="{c}" viewBox="0 0 10 10" refX="9" refY="5" '
            f'markerWidth="7" markerHeight="7" orient="auto-start-reverse">'
            f'<path d="M1 1.5L9 5L1 8.5z" class="ah"/></marker>'
            for c in MARKER_COLORS)
        body = "\n".join(self.p)
        svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.w} {self.h}" '
               f'class="sch" role="img" aria-label="{escape(self.label)}" style="--sw:{self.w}px">\n'
               f'<title>{escape(self.label)}</title>\n'
               f'<defs><style>\n{STYLE}\n</style>{defs}</defs>\n'
               f'<rect class="bg" width="{self.w}" height="{self.h}"/>\n{body}\n</svg>\n')
        assert "\n\n" not in svg
        (OUT / f"projet-{name}.svg").write_text(svg)


GROUPS = [
    ("cnpg", "CloudNativePG", "cnpg",
     [("cnpg-system", ["Opérateur CNPG"]), ("groupe-cnpg", ["PostgreSQL ×3", "Services rw · ro"])]),
    ("obs", "Observabilité", "observabilite",
     [("monitoring", ["Prometheus", "Grafana", "Loki"])]),
    ("argo", "ArgoCD", "argocd",
     [("argocd", ["ArgoCD"]), ("groupe-argocd", ["Application", "App déployée"])]),
    ("long", "Longhorn", "longhorn",
     [("longhorn-system", ["Manager · UI · CSI"]), ("groupe-longhorn", ["PVC longhorn"])]),
    ("chaos", "Chaos Mesh", "chaos",
     [("chaos-mesh", ["Contrôleur", "Dashboard"]), ("groupe-chaos", ["Cible nginx ×4"])]),
]


# ======================================================================
# 1. Architecture cible d'ENSAI-cloud
# ======================================================================
def cible():
    s = Svg("ci", 1000, 528,
            "Architecture d'ENSAI-cloud : tout est dans le tailnet Tailscale. Le poste de pilotage "
            "parle à l'API du master sur le port 6443 ; chaque groupe possède deux nœuds k3s agent "
            "où tournent ses briques, dans ses namespaces.")
    # Tailnet
    s.g("acc")
    s.rect(10, 10, 980, 508, "zone", rx=16)
    s.logo("tailscale", 28, 22, 16)
    s.kicker(52, 35, "Tailnet ENSAI-cloud · Tailscale (WireGuard) · adresses 100.x.y.z", g="cc")
    s.end()

    # Poste de pilotage
    s.card(30, 56, 196, 104, "Machines hôtes", "Poste de pilotage",
           ["kubectl · helm", "kubeconfig admin"], g="acc")
    s.g("acc")
    s.logo("kubernetes", 172, 64, 20)
    s.logo("helm", 198, 64, 20)
    s.end()
    s.line(226, 108, 268, 108, g="acc")
    s.lab(247, 100, ":6443", g="cc acc")

    # Master
    s.g("acc")
    s.rect(270, 56, 702, 104, "gz", rx=10)
    s.logo("k3s", 290, 70, 30)
    s.kicker(332, 80, "Plan de contrôle · VM de l'enseignant", g="cc")
    s.text(332, 100, "master · k3s server", "t")
    x = 290
    for lbl, w in [("API server :6443", 136), ("scheduler", 92), ("controller-manager", 146), ("datastore", 92)]:
        s.chip(x, 116, w, lbl, h=28)
        x += w + 10
    s.chip(x, 116, 972 - 20 - x, "taint NoSchedule", h=28, cls="box dash", tcls="m mu")
    s.end()

    # Bus agents <-> master
    W, GAP, X0 = 178, 13, 30
    cxs = [X0 + (W + GAP) * i + W / 2 for i in range(5)]
    s.line(621, 160, 621, 178, g="neu", arrow=False)
    s.line(cxs[0], 178, cxs[-1], 178, g="neu", arrow=False)
    for cx in cxs:
        s.line(cx, 178, cx, 200, g="neu", arrow=False)
    s.rect(321, 170, 170, 16, "bg", rx=3)
    s.text(406, 182, "API :6443 · kubelet :10250", "m mu", "middle")

    logos = {"cnpg": ["postgresql"], "obs": ["prometheus", "grafana"], "argo": ["argo"],
             "long": ["longhorn"], "chaos": ["chaosmesh"]}
    for i, (g, name, label, nss) in enumerate(GROUPS):
        x, cx = X0 + (W + GAP) * i, cxs[i]
        s.g(g)
        s.rect(x, 200, W, 298, "gz", rx=10)
        ls = logos[g]
        size = 34
        lx = cx - (len(ls) * size + (len(ls) - 1) * 12) / 2
        for k, lg in enumerate(ls):
            s.logo(lg, lx + k * (size + 12), 214, size)
        s.text(cx, 272, name, "t cc", "middle")
        s.text(cx, 289, f"groupe={label}", "m mu", "middle")
        y = 314
        for ns, chips in nss:
            s.kicker(x + 12, y, ns)
            y += 6
            for c in chips:
                s.chip(x + 10, y, W - 20, c)
                y += 32
            y += 14
        for j in range(2):
            nx = cx - 63 + j * 68
            s.rect(nx, 446, 58, 30, "box", rx=5)
            s.p.append(f'<path d="M{nx+12} 455h34M{nx+12} 461h34M{nx+12} 467h34" class="ln {g} srv"/>')
        s.end()
    s.save("cible")


# ======================================================================
# 2. Plateforme assemblée (restitution)
# ======================================================================
def plateforme():
    s = Svg("pl", 1190, 300,
            "Plateforme assemblée : ArgoCD lit le dépôt Git et déploie l'application, qui écrit dans "
            "PostgreSQL via le service rw de CNPG ; les volumes sont portés par Longhorn ; Grafana "
            "supervise l'ensemble pendant que Chaos Mesh injecte des pannes.")
    xs = [20, 270, 520, 770, 1020]
    W, Y, H = 150, 112, 76
    boxes = [("neu", "Dépôt Git", "Dépôt public", "manifests"),
             ("argo", "ArgoCD", "ArgoCD", "Application"),
             ("acc", "groupe-argocd", "Application", "backend Python"),
             ("cnpg", "CNPG", "PostgreSQL ×3", "Cluster"),
             ("long", "Longhorn", "Volumes ×2", "StorageClass")]
    for x, (g, k, t, m) in zip(xs, boxes):
        s.card(x, Y, W, H, k, t, m, g=g)
    for i, (lbl, g) in enumerate([("pull ~3 min", "argo"), ("sync · self-heal", "argo"),
                                  ("SQL via -rw", "cnpg"), ("PVC répliqués", "long")]):
        x1, x2 = xs[i] + W, xs[i + 1]
        s.line(x1 + 2, Y + H / 2, x2 - 2, Y + H / 2, g=g)
        s.lab((x1 + x2) / 2, Y + H / 2 - 10, lbl, g="cc " + g, cls="lb")
    tops = [xs[k] + W / 2 for k in (2, 3, 4)]
    s.card(420, 14, 400, 48, None, "Grafana · Prometheus · Loki", None, g="obs", anchor="middle")
    s.path(f"M620 62V86", g="obs", dash=True, arrow=False)
    s.path(f"M{tops[0]} 86H{tops[2]}", g="obs", dash=True, arrow=False)
    for x in tops:
        s.path(f"M{x} 86V{Y-2}", g="obs", dash=True, arrow=False, start=True)
    s.lab(832, 44, "supervise : métriques et logs", anchor="start", g="cc obs", cls="lb")
    s.card(420, 238, 400, 48, None, "Chaos Mesh · game day", None, g="chaos", anchor="middle")
    for x in tops[:2]:
        s.line(x, 238, x, Y + H + 2, g="chaos", dash=True)
    s.lab(832, 268, "injecte des pannes : pod-kill, latence", anchor="start", g="cc chaos", cls="lb")
    s.save("plateforme")


# ======================================================================
# 3. CNPG : opérateur et bascule
# ======================================================================
def cnpg():
    s = Svg("cn", 1000, 520,
            "CloudNativePG : l'opérateur lit la ressource Cluster et crée trois instances PostgreSQL "
            "sur trois nœuds. Le service rw pointe vers la primaire, ro vers les répliques. "
            "Quand le nœud de la primaire s'arrête, une réplique est promue et rw la suit : "
            "le client garde la même adresse.")
    # Ligne opérateur
    s.g("cnpg")
    s.rect(20, 20, 210, 70, "gz", rx=10)
    s.text(36, 44, "kind: Cluster", "m")
    s.text(36, 61, "instances: 3", "m")
    s.text(36, 78, "storage: 1Gi", "m")
    s.end()
    s.card(330, 20, 230, 70, "cnpg-system", "Opérateur CNPG", "réconcilie en continu", g="cnpg")
    s.line(232, 55, 328, 55, g="cnpg")
    s.lab(280, 47, "observe", g="cc cnpg")
    s.line(562, 55, 658, 55, g="cnpg")
    s.lab(610, 47, "crée, répare", g="cc cnpg")
    for k, c in enumerate(["pods + PVC", "Services", "Secret"]):
        s.chip(660 + k * 110, 41, 100, c, g="cnpg", h=28)
    def panel(ox, after):
        s.g("neu")
        s.rect(ox, 116, 470, 390, "box", rx=12)
        s.end()
        s.kicker(ox + 20, 140, "Après l'arrêt du nœud A" if after else "Fonctionnement normal",
                 g="cc ko" if after else "")
        # client
        s.chip(ox + 20, 156, 150, "pod psql", g="acc", h=44, cls="gz", sub="INSERT chaque seconde")
        # nœuds
        nx = [ox + 20, ox + 170, ox + 320]
        prim = 1 if after else 0
        for i, x in enumerate(nx):
            down = after and i == 0
            s.g("neu" + (" down" if down else ""))
            s.rect(x, 300, 130, 128, "box node", rx=10)
            s.text(x + 12, 320, f"nœud {'ABC'[i]}", "m mu")
            role = "primaire" if i == prim else "réplique"
            s.g("cnpg")
            s.rect(x + 12, 330, 106, 40, "solid" if i == prim else "gz", rx=6)
            s.text(x + 65, 355, role, "tb inv" if i == prim else "tb", "middle")
            s.rect(x + 12, 380, 106, 34, "box", rx=6)
            s.text(x + 65, 402, f"PVC pg-{i+1}", "m", "middle")
            s.end()
            s.end()
            if down:
                s.cross(x + 112, 316)
                s.text(x + 65, 446, "k3s-agent arrêté", "m cc ko", "middle")
        # services
        rw_x = nx[prim] + 65
        s.chip(ox + 203, 166, 64, "-rw", g="cnpg", h=26, tcls="m")
        s.line(ox + 170, 179, ox + 201, 179, g="acc")
        ro = nx[2] + 65 if after else (nx[1] + nx[2]) / 2 + 65
        s.chip(ox + 330, 166, 64, "-ro", g="cnpg", h=26, tcls="m")
        # rw -> primaire
        s.path(f"M{ox+235} 192V{240}H{rw_x}V{328}", g="cnpg")
        # ro -> répliques
        reps = [i for i in range(3) if i != prim and not (after and i == 0)]
        for i in reps:
            s.path(f"M{ox+362} 192V{262}H{nx[i]+65}V{328}", g="neu", dash=True)
        if after:
            s.lab(ox + 224, 262, "-rw suit la", anchor="end", g="cc cnpg")
            s.lab(ox + 224, 278, "nouvelle primaire", anchor="end", g="cc cnpg")
        else:
            s.lab(ox + 160, 232, "écritures", g="cc cnpg")
            s.lab(ox + 400, 256, "lectures", anchor="middle")
        # réplication
        src = nx[prim] + 65
        for i in reps:
            s.path(f"M{src} 428V{462}H{nx[i]+65}V{430}", g="cnpg", arrow=True)
        s.lab((src + nx[reps[-1]] + 65) / 2, 482, "réplication streaming (WAL)", g="cc cnpg")
        if after:
            s.lab(ox + 20, 222, "même adresse pour le client", anchor="start", g="cc ok")

    panel(20, False)
    panel(510, True)
    s.save("cnpg")


# ======================================================================
# 4. Observabilité : pull des métriques, push des logs
# ======================================================================
def observabilite():
    s = Svg("ob", 1180, 440,
            "Observabilité : sur chaque nœud, node-exporter expose les métriques que Prometheus vient "
            "chercher (pull), et Alloy pousse les logs des pods vers Loki (push). Grafana interroge "
            "Prometheus et Loki ; le Prometheus Operator configure les cibles à partir des ServiceMonitor "
            "et PodMonitor.")
    nodes = [("groupe=cnpg", 30), ("groupe=argocd", 158), ("… tous les nœuds", 286)]
    for name, y in nodes:
        s.g("neu")
        s.rect(20, y, 340, 112, "box node", rx=10)
        s.text(36, y + 22, f"nœud {name}", "m mu")
        s.end()
        s.chip(36, y + 36, 130, "pods", g="neu", h=64, cls="gz", sub="logs stdout")
        s.chip(196, y + 36, 148, "node-exporter", g="obs", h=28, cls="box strong")
        s.chip(196, y + 72, 148, "Alloy", g="obs", h=28, cls="box strong")
        s.line(166, y + 86, 194, y + 86, g="neu")
        # stubs vers les bus
        s.line(344, y + 50, 376, y + 50, g="obs", arrow=False)
        s.line(344, y + 86, 396, y + 86, g="obs", arrow=False, dash=True)
    # bus métriques (pull) et logs (push)
    s.line(376, 80, 376, 336, g="obs", arrow=False)
    s.line(396, 116, 396, 372, g="obs", arrow=False, dash=True)
    s.path("M378 157H568", g="obs", start=True, arrow=False)
    s.lab(472, 148, "scrape /metrics", g="cc obs")
    s.lab(472, 174, "Prometheus tire (pull)", cls="m mu")
    s.path("M396 327H568", g="obs", dash=True)
    s.lab(472, 318, "push des logs", g="cc obs")
    s.lab(472, 344, "Alloy envoie", cls="m mu")

    # Namespace monitoring
    s.g("obs")
    s.rect(552, 14, 458, 412, "zone", rx=14)
    s.kicker(570, 38, "namespace monitoring · nœuds groupe=observabilite", g="cc")
    s.end()
    s.card(570, 56, 180, 64, None, "Prometheus Operator", "kube-prometheus-stack", g="obs", cls="box")
    s.card(810, 56, 180, 64, None, "ServiceMonitor", "PodMonitor (CRD)", g="neu", cls="box")
    s.line(808, 88, 752, 88, g="obs")
    s.lab(780, 80, "lit", g="cc obs")
    s.line(660, 120, 660, 128, g="obs")
    s.card(570, 130, 180, 56, None, "Prometheus", "métriques · 1 jour", g="obs")
    s.card(570, 300, 180, 56, None, "Loki", "logs · SingleBinary", g="obs")
    s.card(810, 214, 180, 56, None, "Grafana", "dashboards · Explore", g="obs")
    s.path("M752 158H780V230H808", g="obs")
    s.lab(780, 196, "PromQL", g="cc obs")
    s.path("M752 328H780V254H808", g="obs")
    s.lab(780, 292, "LogQL", g="cc obs")
    # utilisateur
    s.card(1040, 214, 124, 56, None, "Navigateur", "port-forward", g="acc", cls="box")
    s.line(1038, 242, 992, 242, g="acc")
    s.save("observabilite")


# ======================================================================
# 5. ArgoCD : boucle de réconciliation
# ======================================================================
def argocd():
    s = Svg("ar", 1000, 400,
            "ArgoCD : on pousse un commit dans le dépôt Git ; le repo-server le récupère environ toutes "
            "les trois minutes ; le contrôleur compare l'état désiré et l'état réel et applique les "
            "écarts dans le namespace groupe-argocd. Une modification manuelle par kubectl est une "
            "dérive, annulée par selfHeal.")
    s.card(20, 60, 190, 76, "Source de vérité", "Dépôt Git public", "manifests/", g="neu")
    s.card(20, 270, 190, 64, None, "Vous", "git commit · git push", g="acc", cls="box")
    s.line(115, 268, 115, 138, g="acc")
    s.lab(115, 205, "git push", g="cc acc")

    s.g("argo")
    s.rect(290, 20, 300, 360, "zone", rx=14)
    s.kicker(310, 44, "namespace argocd", g="cc")
    s.end()
    s.card(320, 60, 240, 64, None, "repo-server", "clone · rend les manifestes", g="argo", cls="box")
    s.card(320, 166, 240, 76, None, "application-controller", ["compare désiré (Git)", "et réel (cluster)"],
           g="argo")
    s.g("argo")
    s.rect(320, 286, 240, 76, "box", rx=10)
    s.text(336, 308, "kind: Application", "m")
    s.text(336, 325, "destination: groupe-argocd", "m mu")
    s.text(336, 342, "automated: prune, selfHeal", "m mu")
    s.end()
    s.line(212, 92, 318, 92, g="argo", start=True, arrow=False)
    s.lab(265, 84, "pull ~3 min", g="cc argo")
    s.line(440, 124, 440, 164, g="argo")
    s.lab(446, 148, "état désiré", anchor="start", g="cc argo")
    s.line(440, 286, 440, 244, g="argo")
    s.lab(446, 268, "configure", anchor="start", cls="m mu")

    # cluster
    s.g("neu")
    s.rect(680, 20, 300, 260, "zone", rx=14)
    s.kicker(700, 44, "namespace groupe-argocd")
    s.end()
    s.g("acc")
    s.rect(700, 60, 260, 108, "gz", rx=10)
    s.text(716, 84, "Deployment", "t")
    s.text(716, 102, "replicas: 3", "m mu")
    for k in range(3):
        s.rect(716 + k * 52, 116, 40, 36, "box", rx=6)
        s.text(736 + k * 52, 139, "pod", "m", "middle")
    s.end()
    s.chip(700, 184, 260, "Service", g="acc", h=30)
    s.line(562, 192, 678, 192, g="argo")
    s.lab(620, 184, "sync (apply)", g="cc argo")
    s.line(678, 224, 562, 224, g="neu", dash=True)
    s.lab(620, 242, "état réel (watch)", cls="m mu")
    # dérive
    s.g("ko")
    s.rect(700, 318, 260, 58, "box dash", rx=10)
    s.text(830, 341, "kubectl scale / delete", "m", "middle")
    s.text(830, 360, "modification manuelle", "m mu", "middle")
    s.end()
    s.line(830, 316, 830, 282, g="ko")
    s.lab(838, 302, "dérive", anchor="start", g="cc ko")
    s.lab(620, 262, "selfHeal : Git gagne", g="cc ok")
    s.save("argocd")


# ======================================================================
# 6. Longhorn : local-path contre Longhorn
# ======================================================================
def longhorn():
    s = Svg("lo", 1000, 430,
            "local-path contre Longhorn : avec local-path, le volume n'existe que sur le disque du nœud A ; "
            "si A s'arrête, le pod recréé sur B reste Pending. Avec Longhorn, chaque écriture va sur deux "
            "répliques (A et B) ; si A s'arrête, le pod repart sur B avec ses données.")
    s.kicker(365, 30, "Avant", "middle")
    s.kicker(785, 30, "Le nœud A s'arrête", "middle", g="cc ko")

    def node(x, y, name, down=False):
        s.g("neu" + (" down" if down else ""))
        s.rect(x, y, 185, 160, "box node", rx=10)
        s.text(x + 12, y + 20, name, "m mu")
        s.end()
        if down:
            s.cross(x + 168, y + 16)

    def pod(x, y, state=None, g="acc"):
        s.g(g)
        s.rect(x, y, 161, 40, "gz" if state != "Pending" else "box dash", rx=6)
        s.text(x + 14, y + 25, "pod app", "tb")
        if state:
            s.text(x + 147, y + 25, state, "m cc", "end")
        s.end()

    def vol(x, y, label, sub, g="long", cls="gz"):
        s.g(g)
        s.rect(x, y, 161, 44, cls, rx=6)
        s.text(x + 14, y + 19, label, "tb")
        s.text(x + 14, y + 35, sub, "m mu")
        s.end()

    rows = [(50, "local-path", ["1 dossier", "sur 1 disque"], "neu"),
            (250, "longhorn", ["2 répliques", "sur 2 nœuds"], "long")]
    for y, name, sub, g in rows:
        s.g(g)
        s.rect(20, y, 130, 160, "gz", rx=10)
        s.kicker(34, y + 24, "StorageClass", g="cc")
        s.text(34, y + 48, name, "t")
        s.text(34, y + 72, sub[0], "m mu")
        s.text(34, y + 88, sub[1], "m mu")
        s.end()
        # Avant
        node(170, y, "nœud A")
        node(375, y, "nœud B")
        # Après
        node(590, y, "nœud A", down=True)
        node(795, y, "nœud B")

    # --- local-path avant
    y = 50
    pod(182, y + 34, "Running")
    vol(182, y + 104, "PV local-path", "/var/lib/rancher/…", g="neu")
    s.line(262, y + 74, 262, y + 102, g="neu")
    s.text(467, y + 98, "rien", "m mu", "middle")
    # --- local-path après
    s.g("down")
    vol(602, y + 104, "PV local-path", "bloqué sur A", g="neu")
    s.end()
    pod(807, y + 34, "Pending", g="ko")
    s.path(f"M887 {y+76}V{y+92}H683V{y+102}", g="ko", dash=True)
    s.cross(785, y + 92, 7)
    s.lab(887, y + 140, "nodeAffinity : nœud A", g="cc ko")

    # --- longhorn avant
    y = 250
    pod(182, y + 34, "Running")
    vol(182, y + 104, "réplique 1", "/var/lib/longhorn")
    vol(387, y + 104, "réplique 2", "/var/lib/longhorn")
    s.line(262, y + 74, 262, y + 102, g="long")
    s.path(f"M343 {y+54}H467V{y+102}", g="long")
    s.lab(405, y + 46, "écrit sur les 2", g="cc long")
    # --- longhorn après
    s.g("down")
    vol(602, y + 104, "réplique 1", "injoignable")
    s.end()
    vol(807, y + 104, "réplique 2", "données intactes")
    pod(807, y + 34, "Running", g="ok")
    s.line(887, y + 74, 887, y + 102, g="long")
    s.check(795 + 166, y + 16)
    s.lab(785, 426, "le pod repart sur B avec ses données", g="cc long")
    s.save("longhorn")


# ======================================================================
# 7. Chaos Mesh : contrôleur et daemon
# ======================================================================
def chaos():
    s = Svg("ch", 1000, 400,
            "Chaos Mesh : on applique une expérience (PodChaos, NetworkChaos, StressChaos). Le contrôleur "
            "choisit les pods ciblés par le sélecteur et donne l'ordre au chaos-daemon du nœud concerné, "
            "qui agit directement sur le conteneur via containerd ou tc netem. Le client mesure l'impact.")
    s.g("chaos")
    s.rect(20, 50, 200, 112, "gz", rx=10)
    s.kicker(36, 74, "groupe-chaos", g="cc")
    for k, t in enumerate(["PodChaos", "NetworkChaos", "StressChaos"]):
        s.text(36, 98 + 20 * k, t, "m")
    s.end()
    s.card(20, 210, 200, 64, None, "Dashboard", ":2333 · port-forward", g="chaos", cls="box")

    s.g("chaos")
    s.rect(270, 30, 240, 340, "zone", rx=14)
    s.kicker(290, 54, "namespace chaos-mesh", g="cc")
    s.end()
    s.card(290, 80, 200, 92, None, "chaos-controller", ["selector: app=cible", "mode: one", "duration: 2m"],
           g="chaos")
    s.line(222, 106, 288, 106, g="chaos")
    s.lab(255, 98, "watch", g="cc chaos")
    s.path("M222 242H250V150H288", g="chaos")
    s.lab(254, 200, "crée", anchor="start", g="cc chaos")
    s.text(290, 300, "Aucun privilège ici :", "m mu")
    s.text(290, 318, "c'est le daemon de chaque", "m mu")
    s.text(290, 336, "nœud qui agit.", "m mu")

    def node(y, client):
        s.g("neu")
        s.rect(560, y, 420, 164, "box node", rx=10)
        s.text(574, y + 22, "nœud k3s agent", "m mu")
        s.end()
        s.card(574, y + 36, 156, 70, None, "chaos-daemon", ["DaemonSet", "privilégié"], g="chaos")
        s.text(574, y + 128, "containerd.sock", "m mu")
        s.text(574, y + 144, "/run/k3s/containerd/", "m mu")
        for k in range(2):
            s.chip(790 + k * 90, y + 44, 74, "cible", g="acc", h=54, cls="gz")
        if client:
            s.chip(790, y + 116, 164, "client · wget 0,5 s", g="neu", h=30, tcls="m")
            s.path(f"M872 {y+114}V{y+100}", g="neu", dash=True)
        s.path(f"M732 {y+71}H788", g="chaos")
        return y + 71

    y1 = node(30, False)
    y2 = node(206, True)
    s.lab(760, 63, "agit", g="cc chaos")
    s.path(f"M492 126H525V{y1}H572", g="chaos", dash=True)
    s.path(f"M525 126V{y2}H572", g="chaos", dash=True, arrow=True)
    s.lab(525, 190, "ordre gRPC", g="cc chaos")
    s.lab(770, 392, "pod-kill · tc netem (latence) · stress CPU", g="cc chaos")
    s.save("chaos-mesh")


for f in [cible, plateforme, cnpg, observabilite, argocd, longhorn, chaos]:
    f()
print("ok")
