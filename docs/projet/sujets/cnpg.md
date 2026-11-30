<p class="kicker">Projet · Sujet CNPG</p>

# PostgreSQL haute disponibilité avec CloudNativePG

<div class="fiche" markdown>
<div markdown>
Objectifs

- Comprendre le pattern **opérateur** : CRD + contrôleur qui réconcilie l'état
- Déployer un cluster PostgreSQL de 3 instances (1 primaire, 2 répliques) réparti sur plusieurs nœuds
- Provoquer la panne de l'instance primaire et observer la bascule automatique (failover)
</div>
<div markdown>
Livrables

- [ ] Un `README.md` : commandes, `values.yaml`, manifestes, difficultés
- [ ] Une démonstration de 10 minutes
</div>
<div markdown>
Groupe

- Label des nœuds : `groupe=cnpg`
- Namespace de travail : `groupe-cnpg`
- Cluster installé ([installation](../installation.md)) et [règles du jeu](../index.md#regles-du-jeu-tout-le-monde-est-administrateur) lues
</div>
</div>

## Pourquoi c'est utile

Faire tourner une base de données dans Kubernetes avec un simple StatefulSet ([TP 4](../../tps/4_gestion_de_la_persistance.md)) laisse tout le travail difficile à votre charge : réplication, bascule en cas de panne, sauvegardes. Un **opérateur** encode ce savoir-faire d'administrateur de bases de données dans un contrôleur Kubernetes. Vous décrivez *ce que vous voulez* (« un cluster PostgreSQL de 3 instances ») et l'opérateur s'occupe du *comment*.

<figure class="schema">
<div class="canvas">
--8<-- "assets/projet-cnpg.svg"
</div>
<figcaption>L'opérateur transforme une ressource <code>Cluster</code> en trois instances réparties sur trois nœuds. Le Service <code>-rw</code> suit toujours la primaire : après la panne, le client écrit à la même adresse.</figcaption>
</figure>

## Étapes guidées

!!! tip "Avant de commencer : le namespace du groupe"

    ```bash
    kubectl create namespace groupe-cnpg
    kubectl label namespace groupe-cnpg groupe=cnpg
    kubectl config set-context --current --namespace=groupe-cnpg   # facultatif : namespace par défaut
    ```

    Les namespaces des opérateurs sont créés par Helm avec `--create-namespace` (voir [D.3](../installation.md#d3-creer-le-namespace-de-son-groupe)).

1. **Installer l'opérateur** avec le chart Helm officiel (`cnpg/cloudnative-pg`, namespace `cnpg-system`). Listez les CRD créées : `kubectl get crd | grep cnpg`.
2. **Installer le plugin kubectl** `cnpg` (voir la documentation) : `kubectl cnpg status <cluster>` sera votre meilleur outil.
3. **Créer un `Cluster`** (`apiVersion: postgresql.cnpg.io/v1`) dans `groupe-cnpg` :
   - 3 instances, 1 Gi de stockage ;
   - placé sur vos nœuds (`spec.affinity.nodeSelector` avec `groupe: cnpg`) ;
   - observez où sont placées les 3 instances et pourquoi (anti-affinité).
4. **Explorer ce que l'opérateur a créé** : pods, PVC, Services `-rw`, `-ro`, `-r`, Secret `<cluster>-app`. À quoi sert chaque Service ?
5. **Se connecter** avec un pod `psql` en utilisant les identifiants du Secret, créer une table et insérer des lignes en continu (une boucle toutes les secondes) via le Service `-rw`.
6. **Provoquer la panne** : identifiez le nœud de l'instance primaire (`kubectl cnpg status`), puis faites arrêter ce nœud (`sudo systemctl stop k3s-agent`). Observez : quelle instance est promue ? Combien de temps la boucle d'écriture est-elle interrompue ?
7. **Redémarrer le nœud** et observer le retour de l'ancienne primaire : quel rôle reprend-elle ?

## Critères de réussite (démo)

- [ ] `kubectl cnpg status` montre 3 instances saines réparties sur au moins 2 nœuds
- [ ] La boucle d'écriture reprend toute seule après la panne de la primaire, sans changer l'adresse de connexion
- [ ] Vous savez expliquer le rôle des Services `-rw` et `-ro`

## Bonus

- **Bascule planifiée** (switchover) avec `kubectl cnpg promote` : quelle différence avec un failover ?
- **Métriques** : chaque instance expose des métriques Prometheus sur le port `metrics` (9187). Avec le groupe observabilité, créez un `PodMonitor` (sélecteur `cnpg.io/cluster: <cluster>`) et importez le dashboard Grafana CloudNativePG.
- **Stockage Longhorn** : avec le groupe longhorn, recréez le cluster avec `storageClass: longhorn`. Que change-t-on quand une instance perd son nœud ?
- Brancher le backend Python des TP précédents sur le Service `-rw`.

## Pièges connus

- Avec `local-path`, le volume d'une instance est lié à son nœud : si le nœud ne revient pas, l'instance ne peut pas redémarrer ailleurs. Comment CNPG compense-t-il ? (indice : il y a 3 copies des données).
- Avec un seul nœud, les 3 instances sont sur la même machine : la panne de nœud ne prouve rien.
- L'option `spec.monitoring.enablePodMonitor` est dépréciée dans les versions récentes : créez le `PodMonitor` vous-même.

## Documentation

- CloudNativePG : <https://cloudnative-pg.io/docs/>
- Chart Helm : <https://github.com/cloudnative-pg/charts>
