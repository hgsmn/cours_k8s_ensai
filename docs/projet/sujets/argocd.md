<p class="kicker">Projet · Sujet ArgoCD</p>

# Déploiement GitOps avec ArgoCD

<div class="fiche" markdown>
<div markdown>
Objectifs

- Installer ArgoCD et comprendre son fonctionnement (réconciliation Git → cluster)
- Déployer une application à partir d'un dépôt Git
- Démontrer la synchronisation automatique et l'auto-réparation (self-heal)
</div>
<div markdown>
Livrables

- [ ] Un `README.md` : commandes, `values.yaml`, manifestes, difficultés
- [ ] Une démonstration de 10 minutes
</div>
<div markdown>
Groupe

- Label des nœuds : `groupe=argocd`
- Namespace de travail : `groupe-argocd`
- Cluster installé ([installation](../installation.md)) et [règles du jeu](../index.md#regles-du-jeu-tout-le-monde-est-administrateur) lues
</div>
</div>

## Pourquoi c'est utile

Jusqu'ici, vous déployez avec `kubectl apply` ou `helm install` depuis votre poste. Qui a déployé quoi ? Quelle version tourne vraiment ? Avec le **GitOps**, le dépôt Git devient la **seule source de vérité** : un contrôleur dans le cluster (ArgoCD) compare en permanence ce qui est dans Git avec ce qui tourne, et corrige les écarts. Pour déployer, on fait un commit.

<figure class="schema">
<div class="canvas">
--8<-- "assets/projet-argocd.svg"
</div>
<figcaption>Le cluster suit Git, pas l'inverse : ArgoCD compare en boucle l'état désiré et l'état réel, et annule toute dérive manuelle (<code>selfHeal</code>).</figcaption>
</figure>

## Étapes guidées

!!! tip "Avant de commencer : le namespace du groupe"

    ```bash
    kubectl create namespace groupe-argocd
    kubectl label namespace groupe-argocd groupe=argocd
    kubectl config set-context --current --namespace=groupe-argocd   # facultatif : namespace par défaut
    ```

    Les namespaces des opérateurs sont créés par Helm avec `--create-namespace` (voir [D.3](../installation.md#d3-creer-le-namespace-de-son-groupe)).

1. **Préparer un dépôt Git public** (GitHub, GitLab…) contenant les manifestes d'une application (Deployment + Service), par exemple l'API Python des TP précédents ou un simple `nginx`.
2. **Installer ArgoCD** avec le chart `argo/argo-cd` dans le namespace `argocd` :
   - composants sur vos nœuds (`global.nodeSelector` `groupe: argocd`) ;
   - pas de haute disponibilité, Dex désactivé ;
   - mode `server.insecure` pour y accéder simplement par `kubectl port-forward`.
3. **Se connecter** à l'interface : mot de passe initial dans le Secret `argocd-initial-admin-secret`. Installez aussi la CLI `argocd` (facultatif).
4. **Créer une `Application`** (CRD `argoproj.io/v1alpha1`) **en YAML**, pas par l'interface :
   - source : votre dépôt, branche, dossier ;
   - destination : namespace `groupe-argocd` (option `CreateNamespace=true`) ;
   - `syncPolicy.automated` avec `prune` et `selfHeal`.
5. **Déployer par commit** : changez le nombre de réplicas ou le texte de l'application dans Git, poussez, et observez ArgoCD appliquer la modification.
6. **Tester l'auto-réparation** : supprimez le Deployment à la main avec `kubectl`, puis faites un `kubectl scale` manuel. Que fait ArgoCD ?

## Critères de réussite (démo)

- [ ] Un commit dans Git modifie l'application dans le cluster sans aucune commande `kubectl`
- [ ] Une modification manuelle dans le cluster est annulée automatiquement
- [ ] L'`Application` est elle-même décrite en YAML (et idéalement versionnée dans Git)

## Bonus

- **Helm via ArgoCD** : déployez le chart `backend-app` du [TP 7](../../tps/7_helm.md) avec `values-prod.yaml`.
- **Retour arrière** : un `git revert` comme méthode de rollback. Comparez avec `kubectl rollout undo`.
- **App of apps** ou **ApplicationSet** : une `Application` qui déploie d'autres `Application`.
- **Plateforme** : déployez avec ArgoCD le `Cluster` PostgreSQL du groupe cnpg, ou l'application cible des expériences du groupe chaos.

## Pièges connus

- ArgoCD interroge Git **toutes les 3 minutes environ** : le cluster est privé, les webhooks GitHub ne peuvent pas l'atteindre. Utilisez le bouton *Refresh* pour accélérer.
- Un dépôt privé demande de déclarer des identifiants dans ArgoCD : restez sur un dépôt public.
- `prune: true` supprime ce qui n'est plus dans Git : attention à ce que vous retirez du dépôt.
- ArgoCD consomme pas mal de RAM : surveillez vos nœuds.

## Documentation

- ArgoCD : <https://argo-cd.readthedocs.io/>
- Chart Helm : <https://github.com/argoproj/argo-helm/tree/main/charts/argo-cd>
