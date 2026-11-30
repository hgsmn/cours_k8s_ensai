<p class="kicker">Projet · Sujet Longhorn</p>

# Stockage distribué et répliqué avec Longhorn

<div class="fiche" markdown>
<div markdown>
Objectifs

- Comprendre StorageClass, CSI, PV/PVC et réplication
- Installer Longhorn et l'utiliser comme StorageClass
- Démontrer qu'un pod survit à la perte de son nœud **avec ses données**, là où `local-path` échoue
</div>
<div markdown>
Livrables

- [ ] Un `README.md` : commandes, `values.yaml`, manifestes, difficultés
- [ ] Une démonstration de 10 minutes
</div>
<div markdown>
Groupe

- Label des nœuds : `groupe=longhorn`
- Namespace de travail : `groupe-longhorn`
- Cluster installé ([installation](../installation.md)) et [règles du jeu](../index.md#regles-du-jeu-tout-le-monde-est-administrateur) lues
</div>
</div>

## Pourquoi c'est utile

Le StorageClass `local-path` de k3s crée chaque volume dans un dossier **sur le disque d'un seul nœud**. Si ce nœud tombe, le pod ne peut pas redémarrer ailleurs : ses données sont restées sur la machine éteinte. **Longhorn** découpe le problème autrement : chaque volume est **répliqué sur plusieurs nœuds**, et le pod peut repartir sur n'importe quelle machine avec ses données.

<figure class="schema">
<div class="canvas">
--8<-- "assets/projet-longhorn.svg"
</div>
<figcaption>Ce qui change entre les deux StorageClass : où vivent les données. Avec <code>local-path</code> elles restent prisonnières du nœud arrêté ; avec Longhorn une réplique attend déjà sur un autre nœud.</figcaption>
</figure>

## Étapes guidées

!!! tip "Avant de commencer : le namespace du groupe"

    ```bash
    kubectl create namespace groupe-longhorn
    kubectl label namespace groupe-longhorn groupe=longhorn
    kubectl config set-context --current --namespace=groupe-longhorn   # facultatif : namespace par défaut
    ```

    Les namespaces des opérateurs sont créés par Helm avec `--create-namespace` (voir [D.3](../installation.md#d3-creer-le-namespace-de-son-groupe)).

1. **Vérifier les prérequis** sur tous les nœuds (normalement faits à l'installation) : `open-iscsi` installé et service `iscsid` actif, `nfs-common` installé. L'outil `longhornctl` de Longhorn propose une vérification préalable du cluster.
2. **Installer Longhorn** avec le chart `longhorn/longhorn` dans `longhorn-system`. Dans votre `values.yaml` :
   - `persistence.defaultClassReplicaCount` et `defaultSettings.defaultReplicaCount` à **2** (le cluster a peu de nœuds) ;
   - `persistence.defaultClass: false` : `local-path` reste le StorageClass par défaut, on choisira `longhorn` explicitement ;
   - `defaultSettings.nodeDownPodDeletionPolicy: delete-both-statefulset-and-deployment-pod` (voir pièges).
3. **Ouvrir l'interface** : `kubectl port-forward -n longhorn-system svc/longhorn-frontend 8080:80`. Repérez les nœuds et leurs disques.
4. **Expérience témoin avec `local-path`** : créez un PVC `local-path` et un Deployment (1 réplica, sur vos nœuds) qui écrit la date toutes les 5 s dans un fichier du volume. Faites arrêter le nœud du pod. Le nouveau pod reste `Pending` : pourquoi ? (`kubectl describe pod`, `kubectl get pv -o yaml | grep -A8 nodeAffinity`)
5. **Même expérience avec Longhorn** : PVC avec `storageClassName: longhorn`. Dans l'interface, vérifiez sur quels nœuds sont les 2 répliques. Arrêtez le nœud du pod : le pod repart-il ailleurs ? Le fichier contient-il toujours les anciennes lignes ?
6. **Redémarrer le nœud** et observer dans l'interface la reconstruction (*rebuild*) de la réplique.

## Critères de réussite (démo)

- [ ] Démonstration côte à côte : `local-path` bloqué en `Pending`, Longhorn qui redémarre avec ses données
- [ ] L'interface Longhorn montre les répliques d'un volume réparties sur les machines des étudiants
- [ ] Vous savez expliquer le chemin d'une écriture : pod → volume Longhorn → répliques sur d'autres nœuds

## Bonus

- **Snapshots** et restauration d'un volume ; **agrandissement** d'un PVC à chaud.
- **Volume `ReadWriteMany`** partagé entre plusieurs pods (c'est là que `nfs-common` sert).
- **Performance** : mesurez un `dd` sur un volume `local-path` puis Longhorn. La réplication passe par Tailscale : qu'observez-vous ? Quel compromis disponibilité / performance ?
- **Plateforme** : fournir le stockage du groupe cnpg, et exposer les métriques Longhorn au groupe observabilité.

## Pièges connus

- `iscsid` inactif sur un nœud : les volumes ne s'attachent pas sur ce nœud.
- **Deux StorageClass par défaut** (si `defaultClass` reste à `true`) : comportement imprévisible pour les PVC des autres groupes. Toute modification du StorageClass par défaut s'annonce à toute la salle.
- Nombre de répliques supérieur au nombre de nœuds disponibles : volume `Degraded`.
- Par défaut, Kubernetes ne supprime pas un pod resté sur un nœud injoignable, et Longhorn ne peut pas rattacher le volume ailleurs tant que ce pod existe : c'est le rôle de `nodeDownPodDeletionPolicy`. Comptez quand même plusieurs minutes avant la bascule.
- Longhorn laisse des données dans `/var/lib/longhorn` sur chaque nœud.

## Documentation

- Longhorn : <https://longhorn.io/docs/>
- Paramètres : <https://longhorn.io/docs/latest/references/settings/>
