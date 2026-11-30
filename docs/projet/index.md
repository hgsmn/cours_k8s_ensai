<p class="kicker">Projet · Cluster distribué</p>

# Montons notre propre cloud : ENSAI-cloud

Après avoir mis sous pression les équipes du sspcloud avec des TPs demandant toujours plus de réplicas, il est temps de construire notre propre cluster. Néanmoins, nous n'avons pas de datacenters, ni de serveurs. Ce n'est pas grave, on a nos ordinateurs personnels !

<div class="fiche" markdown>
<div markdown>
Objectifs

- Construire un vrai cluster Kubernetes multi-nœuds réparti entre la machine de l'enseignant et celles des étudiants
- Piloter le cluster à distance avec `kubectl` et un kubeconfig, comme en entreprise
- Installer, en petit groupe, une brique avancée de l'écosystème Kubernetes et la présenter aux autres groupes
</div>
<div markdown>
Livrables (par groupe)

- Un compte rendu comme pour les TPs,
- Les manifests de déploiements (values par exemple),
- Une démonstration si on a le temps.

</div>
<div markdown>
Prérequis

- Une VM ou machine **Linux** (Ubuntu ou Debian), 4 Go de RAM et 2 vCPU minimum
- `kubectl` et `helm` sur la machine hôte
- Avoir suivi les TP, en particulier le [TP 7 (Helm)](../tps/7_helm.md)
</div>
</div>

## Principe

Chaque machine (enseignant et étudiants) rejoint un réseau privé **Tailscale** (VPN maillé basé sur WireGuard) : voir l'**[annexe Tailscale](annexe_tailscale.md)** pour comprendre comment des machines derrière des box différentes se joignent sans ouvrir de port.

| Rôle | Machine | Composant |
|------|---------|-----------|
| Plan de contrôle (master) | VM Linux de l'enseignant | `k3s server` |
| Nœuds de travail | VM/machine Linux des étudiants (au moins un nœud par groupe) | `k3s agent` |
| Poste de pilotage | Machine hôte (enseignant et groupes) | `kubectl` + `helm` + kubeconfig admin |

<figure class="schema">
<div class="canvas">
--8<-- "assets/projet-cible.svg"
</div>
<figcaption>La cible : un plan de contrôle chez l'enseignant, deux nœuds par groupe, et tout le trafic dans le tailnet. Chaque groupe place ses briques sur ses propres nœuds (<code>nodeSelector groupe=…</code>).</figcaption>
</figure>

!!! warning "Contraintes matérielles"

    - k3s ne tourne que sous **Linux** : les étudiants sous Windows/macOS utilisent une VM Linux (Ubuntu ou Debian). WSL2 est déconseillé.
    - Prévoyez **4 Go de RAM et 2 vCPU minimum par VM** : les briques installées (Prometheus, ArgoCD, Longhorn…) sont gourmandes.
    - **2 nœuds par groupe** si possible : la haute disponibilité (CNPG, Longhorn) ne se voit pas avec un seul nœud.

Ports utilisés (tous à l'intérieur du tailnet) : `6443/TCP` (API server), `10250/TCP` (kubelet).

La mise en place pas à pas est décrite dans la page **[Installation du cluster](installation.md)**.

## Sujets avancés en groupe

Chaque groupe reçoit une fiche brève : objectifs, étapes guidées, critères de réussite et bonus. À vous de chercher les détails dans la documentation officielle.

<div class="grid cards" markdown>

-   :material-database-outline: **CloudNativePG** · groupe `cnpg`

    ---

    Base PostgreSQL haute disponibilité avec un opérateur : réplication et bascule automatique.

    <span class="links">[:material-file-document-outline: Fiche sujet](sujets/cnpg.md)</span>

-   :material-chart-line: **Observabilité** · groupe `observabilite`

    ---

    Métriques et logs de tout le cluster : Prometheus, Loki, Grafana.

    <span class="links">[:material-file-document-outline: Fiche sujet](sujets/observabilite.md)</span>

-   :material-source-branch: **ArgoCD** · groupe `argocd`

    ---

    GitOps : Git comme seule source de vérité, synchronisation et auto-réparation.

    <span class="links">[:material-file-document-outline: Fiche sujet](sujets/argocd.md)</span>

-   :material-harddisk: **Longhorn** · groupe `longhorn`

    ---

    Stockage distribué et répliqué : des volumes qui survivent à la perte d'un nœud.

    <span class="links">[:material-file-document-outline: Fiche sujet](sujets/longhorn.md)</span>

-   :material-lightning-bolt-outline: **Chaos Mesh** · groupe `chaos`

    ---

    Ingénierie du chaos : tuer des pods, ajouter de la latence, saturer un CPU.

    <span class="links">[:material-file-document-outline: Fiche sujet](sujets/chaos_mesh.md)</span>

</div>

## Règles du jeu : tout le monde est administrateur

Les briques à installer créent des CRD, des opérateurs et des webhooks : elles nécessitent les droits **cluster-admin**. **Tous les groupes ont donc le même kubeconfig administrateur.** N'importe qui peut casser le cluster de tout le monde : ces règles sont obligatoires.

!!! danger "Règles obligatoires"

    1. **Un namespace par groupe** pour ses applications (les opérateurs gardent le namespace recommandé par leur documentation).
    2. **Tout s'installe via Helm** (`helm upgrade --install … -f values.yaml`) : on sait ce qui est installé et on peut le désinstaller proprement.
    3. **On place ses pods sur ses nœuds** avec un `nodeSelector` sur le label `groupe` (sauf DaemonSets et composants qui doivent tourner partout).
    4. **On ne touche jamais aux ressources d'un autre groupe** ni aux namespaces `kube-system`, `default`.
    5. **Toute action qui touche tout le cluster s'annonce à voix haute avant** : StorageClass par défaut, suppression de CRD, expérience de chaos hors de son namespace, `drain` d'un nœud.
    6. **Chaque commande va dans le README du groupe.**

En cas de catastrophe, l'enseignant réinstalle k3s : c'est l'affaire de quelques minutes, mais tout le monde recommence.

## Déroulé indicatif

| Durée | Étape |
|-------|-------|
| 45 min | [Installation du cluster](installation.md) (parties A à D) |
| 2 h 30 | Travail en groupe : installation, démonstration, README |
| 1 h | Restitution : 10 min par groupe, puis assemblage |

## Restitution : assembler une plateforme

Chaque brique doit d'abord fonctionner **seule**. Si le temps le permet, on les assemble en direct :

!!! example "La plateforme complète"

    **ArgoCD** déploie une application → qui utilise une base **CNPG** → dont les volumes peuvent être portés par **Longhorn** → le tout supervisé dans **Grafana** → pendant que **Chaos Mesh** essaie de tout casser.

<figure class="schema">
<div class="canvas">
--8<-- "assets/projet-plateforme.svg"
</div>
<figcaption>Les cinq briques branchées ensemble : chaque flèche est une intégration à réaliser entre deux groupes pendant la restitution.</figcaption>
</figure>
