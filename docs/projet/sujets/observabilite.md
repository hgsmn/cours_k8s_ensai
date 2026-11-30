<p class="kicker">Projet · Sujet Observabilité</p>

# Observabilité : Prometheus, Loki et Grafana

<div class="fiche" markdown>
<div markdown>
Objectifs

- Installer une stack de métriques complète (Prometheus Operator, node-exporter, Grafana)
- Installer Loki et un collecteur de logs sur chaque nœud
- Construire une vue qui montre l'état de **chaque machine étudiante** du cluster
</div>
<div markdown>
Livrables

- [ ] Un `README.md` : commandes, `values.yaml`, manifestes, difficultés
- [ ] Une démonstration de 10 minutes
</div>
<div markdown>
Groupe

- Label des nœuds : `groupe=observabilite`
- Namespace de travail : `monitoring`
- Cluster installé ([installation](../installation.md)) et [règles du jeu](../index.md#regles-du-jeu-tout-le-monde-est-administrateur) lues
</div>
</div>

## Pourquoi c'est utile

Dans un cluster de dizaines de machines, on ne peut pas faire `kubectl logs` pod par pod ni se connecter en SSH sur chaque nœud pour regarder le CPU. On centralise :

- les **métriques** (chiffres dans le temps : CPU, mémoire, requêtes/s) dans **Prometheus** ;
- les **logs** (lignes de texte) dans **Loki**, collectés sur chaque nœud par **Grafana Alloy** ;
- et on visualise le tout dans **Grafana**.

<figure class="schema">
<div class="canvas">
--8<-- "assets/projet-observabilite.svg"
</div>
<figcaption>Deux chemins opposés : Prometheus <strong>tire</strong> les métriques de node-exporter, Alloy <strong>pousse</strong> les logs vers Loki. Grafana interroge les deux.</figcaption>
</figure>

## Étapes guidées

!!! tip "Avant de commencer : le namespace du groupe"

    ```bash
    kubectl create namespace monitoring
    kubectl label namespace monitoring groupe=observabilite
    kubectl config set-context --current --namespace=monitoring   # facultatif : namespace par défaut
    ```

    Les namespaces des opérateurs sont créés par Helm avec `--create-namespace` (voir [D.3](../installation.md#d3-creer-le-namespace-de-son-groupe)).

1. **Métriques** : installez le chart `prometheus-community/kube-prometheus-stack` dans `monitoring`. Préparez un `values.yaml` léger :
   - rétention courte (1 jour) et requests/limits raisonnables pour Prometheus ;
   - Prometheus et Grafana sur vos nœuds (`nodeSelector` `groupe: observabilite`) ;
   - désactivez la supervision de `kubeControllerManager`, `kubeScheduler`, `kubeProxy` et `kubeEtcd` : dans k3s ces composants sont intégrés au binaire et n'exposent pas leurs métriques comme attendu ;
   - pour que Prometheus découvre les `ServiceMonitor`/`PodMonitor` des autres groupes : `serviceMonitorSelectorNilUsesHelmValues: false` et `podMonitorSelectorNilUsesHelmValues: false`.
2. **Accéder à Grafana** : `kubectl port-forward` sur le Service Grafana, mot de passe admin dans le Secret du chart.
3. **Vérifier node-exporter** : c'est un DaemonSet, il tourne sur toutes les machines. Ouvrez le dashboard « Node Exporter / Nodes » : chaque étudiant retrouve-t-il le CPU de son PC ?
4. **Logs** : installez `grafana/loki` en mode **SingleBinary** (stockage `filesystem`, facteur de réplication 1, caches désactivés). Le chart est complexe : partez de l'exemple « single binary » de la documentation.
5. **Collecte** : installez `grafana/alloy` en DaemonSet, configuré pour lire les logs des pods (`discovery.kubernetes` → `loki.source.kubernetes` → `loki.write`).
6. **Relier** : ajoutez Loki comme source de données dans Grafana, puis dans *Explore* retrouvez les logs d'un pod qui tourne sur la machine d'un **autre** groupe.

## Critères de réussite (démo)

- [ ] Un dashboard montre CPU et mémoire de chaque nœud du cluster, avec le nom des machines
- [ ] Dans Grafana, on affiche les logs d'un pod d'un autre groupe, filtrés par namespace
- [ ] Vous savez expliquer la différence entre métrique et log, et le rôle du Prometheus Operator (`ServiceMonitor`, `PodMonitor`)

## Bonus

- **Alerte** : montrez l'alerte `KubeNodeNotReady` se déclencher quand un étudiant coupe son nœud (ou pendant une expérience du groupe chaos).
- **CNPG** : avec le groupe cnpg, scrapez leur cluster PostgreSQL et importez le dashboard CloudNativePG.
- **Longhorn** : Longhorn expose aussi des métriques ; créez un `ServiceMonitor` et affichez l'état des volumes.
- Créez votre propre dashboard « Cluster projet » : nombre de nœuds Ready, pods par nœud, top 5 des pods consommateurs.

## Pièges connus

- **RAM** : Prometheus et Loki sont gourmands. Surveillez `kubectl top pods -n monitoring` et vos limites.
- **Promtail est en fin de vie** (mars 2026) : n'utilisez pas les nombreux tutoriels qui l'installent, prenez **Alloy**.
- Des cibles `DOWN` dans Prometheus (Status > Targets) : vérifiez d'abord les composants k3s désactivés à l'étape 1.
- Un `ServiceMonitor` ignoré : c'est presque toujours une histoire de labels / sélecteurs.

## Documentation

- kube-prometheus-stack : <https://github.com/prometheus-community/helm-charts/tree/main/charts/kube-prometheus-stack>
- Loki (installation Helm) : <https://grafana.com/docs/loki/latest/setup/install/helm/>
- Alloy : <https://grafana.com/docs/alloy/latest/>
