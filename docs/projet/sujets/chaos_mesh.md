<p class="kicker">Projet · Sujet Chaos Mesh</p>

# Ingénierie du chaos avec Chaos Mesh

<div class="fiche" markdown>
<div markdown>
Objectifs

- Installer Chaos Mesh et comprendre son architecture (contrôleur + daemon sur chaque nœud)
- Mener des expériences sur une application cible : pods tués, latence réseau, stress CPU
- Formuler une **hypothèse** avant chaque expérience, puis la vérifier
</div>
<div markdown>
Livrables

- [ ] Un `README.md` : commandes, `values.yaml`, manifestes, difficultés
- [ ] Une démonstration de 10 minutes
</div>
<div markdown>
Groupe

- Label des nœuds : `groupe=chaos`
- Namespace de travail : `groupe-chaos`
- Cluster installé ([installation](../installation.md)) et [règles du jeu](../index.md#regles-du-jeu-tout-le-monde-est-administrateur) lues
</div>
</div>

## Pourquoi c'est utile

Une application « haute disponibilité » ne l'est vraiment que si on l'a vue survivre à des pannes. L'**ingénierie du chaos** consiste à injecter des pannes **volontairement, de façon contrôlée**, pour vérifier que le système réagit comme prévu, avant que la panne ne se produise pour de vrai. **Chaos Mesh** décrit ces pannes comme des ressources Kubernetes : tuer des pods, ajouter de la latence réseau, saturer un CPU.

<figure class="schema">
<div class="canvas">
--8<-- "assets/projet-chaos-mesh.svg"
</div>
<figcaption>Le contrôleur décide <em>quoi</em> casser, le <code>chaos-daemon</code> privilégié du nœud concerné le fait, en passant par le socket containerd de k3s.</figcaption>
</figure>

## Étapes guidées

!!! tip "Avant de commencer : le namespace du groupe"

    ```bash
    kubectl create namespace groupe-chaos
    kubectl label namespace groupe-chaos groupe=chaos
    kubectl config set-context --current --namespace=groupe-chaos   # facultatif : namespace par défaut
    ```

    Les namespaces des opérateurs sont créés par Helm avec `--create-namespace` (voir [D.3](../installation.md#d3-creer-le-namespace-de-son-groupe)).

1. **Installer Chaos Mesh** avec le chart `chaos-mesh/chaos-mesh` dans `chaos-mesh`. Spécificité k3s : le socket containerd n'est pas à l'emplacement standard :
   ```bash
   --set chaosDaemon.runtime=containerd \
   --set chaosDaemon.socketPath=/run/k3s/containerd/containerd.sock \
   --set dashboard.securityMode=false
   ```
   Le `chaos-daemon` est un DaemonSet : il doit tourner sur **tous** les nœuds. Placez le contrôleur et le dashboard sur vos nœuds.
2. **Ouvrir le dashboard** : `kubectl port-forward -n chaos-mesh svc/chaos-dashboard 2333:2333`.
3. **Déployer une cible** dans `groupe-chaos` : un Deployment `cible` (par exemple `nginx`) avec 4 réplicas exposé par un Service, et un pod client qui l'interroge en boucle (`wget` toutes les 0,5 s) pour voir l'impact en direct.
4. **Expérience 1, PodChaos** : hypothèse « tuer un pod n'interrompt pas le service ». Vérifiez-la :
   ```yaml
   apiVersion: chaos-mesh.org/v1alpha1
   kind: PodChaos
   metadata:
     name: tuer-un-pod
     namespace: groupe-chaos
   spec:
     action: pod-kill
     mode: one
     selector:
       namespaces: ["groupe-chaos"]
       labelSelectors:
         app: cible
   ```
   Puis répétez-la régulièrement avec un `Schedule`. Et avec 1 seul réplica ?
5. **Expérience 2, NetworkChaos** : ajoutez 300 ms de latence sur les pods cibles pendant 2 minutes (`action: delay`, `duration`). Mesurez le temps de réponse côté client.
6. **Expérience 3, StressChaos** : saturez le CPU d'un pod. Que voit-on avec `kubectl top pods` ? Que se passerait-il avec un HPA ([TP 8](../../tps/8_hpa.md)) ?

## Critères de réussite (démo)

- [ ] Chaque expérience est un fichier YAML avec une hypothèse écrite et un résultat observé
- [ ] Démonstration en direct d'au moins deux types de pannes, avec leur impact visible côté client
- [ ] Vous savez expliquer comment Chaos Mesh agit sur un conteneur (rôle du `chaos-daemon` sur chaque nœud)

## Bonus

- **Workflow** : enchaîner plusieurs pannes dans un scénario (`Workflow`).
- **Game day pendant la restitution**, avec l'accord des groupes concernés :
  - tuer l'instance primaire PostgreSQL du groupe cnpg et regarder la bascule ;
  - ajouter de la latence entre une application et sa base ;
  - observer chaque expérience en direct dans les dashboards du groupe observabilité.

## Pièges connus

- **Mauvais socket containerd** : les expériences restent sans effet ou échouent. C'est la spécificité k3s de l'étape 1.
- **NetworkChaos qui échoue** : il repose sur `tc`/`netem` ; vérifiez que le module noyau `sch_netem` est disponible sur les nœuds (`sudo modprobe sch_netem`).
- **Toujours limiter la portée** : `selector.namespaces` explicite, `mode: one` pour commencer, `duration` pour les pannes durables. Toute expérience hors de `groupe-chaos` s'annonce à la salle avant d'être lancée.
- Supprimer une expérience l'arrête : gardez `kubectl delete -f` sous la main.

## Documentation

- Chaos Mesh : <https://chaos-mesh.org/docs/>
- Installation Helm (dont k3s) : <https://chaos-mesh.org/docs/production-installation-using-helm/>
