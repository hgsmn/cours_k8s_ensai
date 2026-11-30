<p class="kicker">Projet · Cluster distribué</p>

# Installation du cluster

Quatre étapes, dans l'ordre : l'enseignant prépare le réseau Tailscale (A) et le plan de contrôle (B), puis chaque groupe ajoute ses nœuds (C) et pilote le cluster depuis sa machine hôte (D).

| Partie | Qui ? | Où ? |
|--------|-------|------|
| [A · Préparation Tailscale](#partie-a-preparation-tailscale) | Enseignant | Console Tailscale |
| [B · Installation du master](#partie-b-installation-du-master) | Enseignant | VM du master |
| [C · Installation des nœuds](#partie-c-installation-des-nuds-etudiants) | Étudiants | VM Linux de chaque étudiant |
| [D · Piloter le cluster](#partie-d-piloter-le-cluster-depuis-la-machine-hote) | Tous | Machine hôte |

---

## k3s en bref { #k3s-en-bref }

[**k3s**](https://docs.k3s.io/) est une distribution Kubernetes **légère et certifiée** (projet CNCF, créé par Rancher) : un seul binaire de moins de 100 Mo, qui démarre en quelques secondes et tourne sur une petite VM. C'est **du vrai Kubernetes** : même API, même `kubectl`, mêmes manifestes, mêmes charts Helm que sur le SSPCloud.

Le binaire joue deux rôles :

- `k3s server` : le plan de contrôle (API server, scheduler, controller-manager, stockage de l'état), sur la VM de l'enseignant ;
- `k3s agent` : un nœud de travail (kubelet, runtime de conteneurs), sur vos VM.

Là où un cluster « nu » demande d'installer chaque brique à la main, k3s arrive **avec ses composants déjà en place** :

| Composant | Rôle | Où le voir |
|-----------|------|------------|
| **containerd** | Exécute les conteneurs | `/run/k3s/containerd/containerd.sock` (utile pour Chaos Mesh) |
| **Flannel** | Réseau des pods (`10.42.x.0/24` par nœud) | Intégré au binaire |
| **CoreDNS** | DNS interne (`<service>.<namespace>.svc.cluster.local`) | `kubectl -n kube-system get pods` |
| **Traefik** | **Ingress controller** | `kubectl -n kube-system get pods,svc` |
| **ServiceLB** | Donne une adresse aux Services `LoadBalancer` (ports ouverts sur les nœuds) | Pods `svclb-*` dans `kube-system` |
| **local-path-provisioner** | StorageClass **par défaut** `local-path` : un dossier sur le disque d'un nœud | `kubectl get storageclass` |
| **metrics-server** | `kubectl top nodes / pods`, HPA | `kubectl top nodes` |
| **SQLite** | Stockage de l'état du cluster (à la place d'etcd) | Sur le master |

!!! info "Un ingress controller est déjà installé : Traefik"

    k3s déploie **Traefik** dans `kube-system` et le déclare comme `IngressClass` **par défaut** (`traefik`). Il écoute sur les ports **80 et 443 de chaque nœud**, grâce à ServiceLB.

    ```bash
    kubectl get ingressclass                  # traefik   (default)
    kubectl -n kube-system get svc traefik    # type LoadBalancer, ports 80 et 443
    ```

---

## Partie A · Préparation Tailscale (enseignant) { #partie-a-preparation-tailscale }

À faire une seule fois, avant la séance.

### A.1 Tailnet dédié

Utilisez un compte / tailnet **dédié au projet** : toute personne ayant la clé étudiants rejoint ce réseau, il ne doit contenir aucun autre appareil personnel.

### A.2 Policy (Access controls)

Chaque nœud k3s annonce son sous-réseau de pods (`10.42.x.0/24`) comme route Tailscale. **Ces routes doivent être approuvées**, sinon le trafic entre pods de nœuds différents est perdu (symptôme : `nslookup` qui timeout dans les pods).

### A.3 Clés d'authentification (Settings > Keys)

| Clé | Options |
|-----|---------|
| **Clé serveur** | non réutilisable, non éphémère |
| **Clé étudiants** | *Reusable*, *Ephemeral*, *Pre-approved*, tag `tag:projet-k3s`, expiration 1 à 2 jours |

!!! warning

    La clé étudiants est lisible sur leurs machines : considérez-la comme publique et révoquez-la après le projet.

---

## Partie B · Installation du master (enseignant) { #partie-b-installation-du-master }

Dans la VM Linux du master :

```bash
# 1. Installer Tailscale (ne PAS faire "tailscale up" : k3s s'en charge)
curl -fsSL https://tailscale.com/install.sh | sh

# 2. Installer k3s en mode serveur
curl -sfL https://get.k3s.io | INSTALL_K3S_EXEC="server \
  --vpn-auth=name=tailscale,joinKey=<CLE_SERVEUR>" sh -

# 3. Déclarer l'IP Tailscale comme IP externe du nœud
#    et l'ajouter au certificat de l'API (pour kubectl depuis les hôtes)
sudo mkdir -p /etc/rancher/k3s
echo "node-external-ip: $(tailscale ip -4)" | sudo tee -a /etc/rancher/k3s/config.yaml
echo "tls-san: $(tailscale ip -4)"          | sudo tee -a /etc/rancher/k3s/config.yaml
sudo systemctl restart k3s

# 4. Vérifier
sudo kubectl get nodes -o wide        # EXTERNAL-IP en 100.x.y.z

# 5. Informations à donner aux étudiants
tailscale ip -4                                   # -> IP_SERVEUR
sudo cat /var/lib/rancher/k3s/server/node-token   # -> TOKEN
```

À écrire dans le chat : **IP_SERVEUR**, **TOKEN**, **CLE_ETUDIANTS**.

!!! tip "Recommandé : réserver le master au plan de contrôle"

    Pour que les briques des groupes ne viennent pas le saturer (vérifiez ensuite que `kubectl get pods -A` reste sain) :

    ```bash
    sudo kubectl taint node <nom-du-master> node-role.kubernetes.io/control-plane=:NoSchedule
    ```

!!! warning

    Pendant le projet, empêchez la mise en veille de la machine qui héberge le master : s'il tombe, tous les nœuds passent `NotReady`.

---

## Partie C · Installation des nœuds étudiants { #partie-c-installation-des-nuds-etudiants }

Dans votre VM / machine Linux. Le hostname doit être **unique** dans la promo :

```bash
sudo hostnamectl set-hostname k3s-<prenom>
```

Remplacez `<IP_SERVEUR>`, `<TOKEN>` et `<CLE_ETUDIANTS>` par les valeurs données par l'enseignant, et `<groupe>` par le nom de votre groupe : `cnpg`, `observabilite`, `argocd`, `longhorn` ou `chaos`.

```bash
# 0. Prérequis Longhorn (stockage distribué) : sur TOUS les nœuds, quel que soit le groupe
sudo apt-get update && sudo apt-get install -y open-iscsi nfs-common
sudo systemctl enable --now iscsid

# 1. Installer Tailscale
curl -fsSL https://tailscale.com/install.sh | sh

# 2. Rejoindre le cluster, avec le label du groupe
curl -sfL https://get.k3s.io | \
  K3S_URL=https://<IP_SERVEUR>:6443 \
  K3S_TOKEN=<TOKEN> \
  INSTALL_K3S_EXEC="agent --vpn-auth=name=tailscale,joinKey=<CLE_ETUDIANTS> \
    --node-label=groupe=<groupe>" sh -

# 3. Déclarer l'IP Tailscale comme IP externe du nœud
sudo mkdir -p /etc/rancher/k3s
echo "node-external-ip: $(tailscale ip -4)" | sudo tee -a /etc/rancher/k3s/config.yaml
sudo systemctl restart k3s-agent

# 4. Vérifier
sudo systemctl status k3s-agent --no-pager
tailscale status            # le master doit apparaître
```

!!! note

    Vérifiez que le fichier `/etc/rancher/k3s/config.yaml` contient bien une IP après `node-external-ip:` (sinon `tailscale ip -4` n'a rien renvoyé : regardez `tailscale status`).

### Vérification globale

```bash
kubectl get nodes -o wide -L groupe     # tous Ready, EXTERNAL-IP en 100.x.y.z, label groupe

# Test du réseau entre nœuds
kubectl create deployment web --image=nginx --replicas=6
kubectl expose deployment web --port=80
kubectl get pods -o wide                # pods répartis sur plusieurs nœuds
kubectl run test --rm -it --image=busybox --restart=Never -- \
  sh -c "nslookup web.default.svc.cluster.local; for i in 1 2 3 4 5 6; do wget -qO- web | grep title; done"
kubectl delete deployment web && kubectl delete svc web
```

---

## Partie D · Piloter le cluster depuis la machine hôte { #partie-d-piloter-le-cluster-depuis-la-machine-hote }

Dans un vrai cluster, on ne se connecte pas en SSH sur le plan de contrôle : on utilise `kubectl` depuis son poste, avec un fichier **kubeconfig** (adresse de l'API + certificat de l'autorité + identifiants). `kubectl` n'est qu'un client HTTPS qui parle à l'API server sur le port 6443.

### D.1 Récupérer le kubeconfig (enseignant)

```bash
# Sur le master
sudo cat /etc/rancher/k3s/k3s.yaml
```

Remplacez `127.0.0.1` par `<IP_SERVEUR>` dans le contenu, puis distribuez le fichier à chaque groupe (ENT, mail…).

### D.2 Se connecter (tous)

L'hôte doit être dans le tailnet :

=== "Linux / macOS"

    ```bash
    sudo tailscale up --auth-key=<CLE_ETUDIANTS>
    ```

=== "Windows"

    Installez l'application Tailscale et saisissez la clé étudiants dans l'interface.

Si ce n'est pas possible, utilisez `kubectl` directement dans votre VM (k3s l'installe aussi sur les agents) et installez-y `helm`.

```bash
# Enregistrer le fichier reçu dans ~/.kube/k3s-projet.yaml
export KUBECONFIG=~/.kube/k3s-projet.yaml
kubectl get nodes -o wide -L groupe
helm version                            # installer helm si besoin
```

### D.3 Créer le namespace de son groupe

Chaque groupe travaille dans **son** namespace (règle n° 1). Un seul membre du groupe le crée :

| Groupe | Namespace de travail |
|--------|----------------------|
| `cnpg` | `groupe-cnpg` |
| `observabilite` | `monitoring` |
| `argocd` | `groupe-argocd` |
| `longhorn` | `groupe-longhorn` |
| `chaos` | `groupe-chaos` |

```bash
NS=groupe-<groupe>                      # ou NS=monitoring pour le groupe observabilite
kubectl create namespace $NS
kubectl label namespace $NS groupe=<groupe>   # pour retrouver qui possède quoi
kubectl get namespaces -L groupe
```

Pour éviter de répéter `-n $NS` à chaque commande, on peut en faire le namespace par défaut du contexte :

```bash
kubectl config set-context --current --namespace=$NS
kubectl config view --minify | grep namespace
```

!!! note "Namespaces des opérateurs"

    Les opérateurs (`cnpg-system`, `argocd`, `longhorn-system`, `chaos-mesh`…) sont installés dans le namespace recommandé par leur documentation : laissez Helm le créer avec `--create-namespace`.

    ```bash
    helm upgrade --install <release> <chart> -n <namespace-operateur> --create-namespace -f values.yaml
    ```

!!! danger "Vous êtes administrateur du cluster de tout le monde"

    Avant d'installer quoi que ce soit, relisez les **[règles du jeu](index.md#regles-du-jeu-tout-le-monde-est-administrateur)**.

---

## Dépannage

| Symptôme | Cause probable | Vérification |
|----------|----------------|--------------|
| Nœud étudiant absent | Mauvais token / IP / clé | `sudo journalctl -u k3s-agent -f` |
| `nslookup` timeout dans les pods | Routes Tailscale `10.42.x.0/24` non approuvées | `ip route show table 52 \| grep 10.42`, console Tailscale > Machines |
| `x509: certificate is valid for ...` depuis l'hôte | IP absente du certificat | `tls-san` dans `config.yaml` du master |
| Pods `Pending` | Ressources insuffisantes, `nodeSelector` erroné | `kubectl describe pod <pod>` |
| Lenteurs | Connexion relayée (DERP) | `tailscale status`, `tailscale ping <IP>` |
| Deux nœuds en conflit | Hostname identique | `hostnamectl` |

Les `NXDOMAIN` affichés par `nslookup web` dans busybox sont normaux (essai des domaines de recherche) ; seule compte la ligne `Name: ... Address: ...`.

---

## Fin du projet

=== "Étudiants (VM)"

    ```bash
    sudo /usr/local/bin/k3s-agent-uninstall.sh
    sudo rm -rf /var/lib/longhorn            # données Longhorn restées sur le disque
    sudo tailscale logout
    ```

=== "Étudiants (hôte)"

    ```bash
    sudo tailscale logout
    rm ~/.kube/k3s-projet.yaml
    ```

=== "Enseignant (master)"

    ```bash
    sudo /usr/local/bin/k3s-uninstall.sh
    sudo tailscale logout
    ```

Puis, dans la console Tailscale : révoquer la clé étudiants et vérifier que la liste des machines est vide.

!!! warning "Avant la séance"

    L'intégration Tailscale de k3s est marquée **expérimentale** : faites une répétition avec au moins une machine réellement extérieure (partage de connexion 4G, par exemple) avant la séance.
