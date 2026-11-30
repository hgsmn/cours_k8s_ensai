<p class="kicker">Projet · Annexe</p>

# Annexe : comment fonctionne Tailscale

**Objectif** : comprendre comment des machines situées derrière des box différentes peuvent former un seul réseau privé, sans ouvrir aucun port.

## Le problème à résoudre

Dans le projet cluster distribué, chaque nœud est sur un réseau différent (domicile, 4G, école) :

- chaque machine a une **IP privée** (`192.168.x.x`) derrière une box qui fait du **NAT** ;
- la box **bloque les connexions entrantes** : personne ne peut joindre directement votre PC depuis Internet ;
- Kubernetes a pourtant besoin que **tous les nœuds se joignent** (API server, kubelet, trafic entre pods).

Solutions classiques :
- **ouvrir des ports** sur chaque box : impossible à grande échelle, et risqué ;
- un **VPN en étoile** (OpenVPN) : tout le trafic passe par un serveur central, qui devient un goulot d'étranglement.

Tailscale propose une troisième voie : un **maillage** où chaque machine parle directement aux autres.

## La fondation : WireGuard

Tailscale s'appuie sur **WireGuard**, un protocole VPN moderne intégré au noyau Linux :

- chaque machine possède une **paire de clés** : la clé privée ne quitte jamais la machine, la clé publique est partagée ;
- deux machines qui connaissent la clé publique de l'autre montent un **tunnel chiffré en UDP** ;
- c'est rapide, simple et très sûr.

**La limite** : WireGuard seul demande de configurer à la main, sur chaque machine, les clés et les adresses de tous les autres pairs. Avec 30 machines dont l'adresse change, c'est ingérable.

**Tailscale = WireGuard + l'automatisation de tout le reste.**

## Deux plans bien séparés

<figure class="schema clair">
<div class="canvas">
--8<-- "assets/tailscale-principe.svg"
</div>
</figure>

## Le plan de contrôle : le serveur de coordination

Quand une machine rejoint le réseau (le **tailnet**) avec un compte ou une *auth key*, le serveur de coordination :

- l'**authentifie** ;
- lui attribue une **IP stable** dans la plage `100.64.0.0/10` (les 100.x.y.z de vos nœuds) ;
- distribue à chaque machine les **clés publiques** et les adresses des autres ;
- transmet les **ACL** (qui a le droit de parler à qui), les **routes** approuvées et la configuration **DNS**.

**Il ne voit jamais le trafic** : il ne fait que de la mise en relation, et ne connaît aucune clé privée.

C'est le service hébergé par Tailscale, ou **Headscale**, une implémentation open source que l'on peut auto-héberger.

## Le plan de données : un maillage direct

- Une fois les clés échangées, les machines montent des **tunnels WireGuard directs**, deux à deux.
- Le trafic nœud A → nœud B **ne passe ni par le serveur de coordination, ni par le master**.
- Si le serveur de coordination tombe, les tunnels déjà établis **continuent de fonctionner** ; seules les nouvelles connexions et les changements de configuration sont bloqués.

## Traverser les NAT sans ouvrir de port

<figure class="schema clair">
<div class="canvas">
--8<-- "assets/tailscale-nat.svg"
</div>
</figure>

## Traverser les NAT : ce qu'il faut retenir

- Une box laisse entrer un paquet UDP **s'il ressemble à la réponse** à un paquet qu'elle a vu sortir.
- En envoyant des paquets **simultanément** l'un vers l'autre, les deux machines « ouvrent » chacune un passage dans leur propre box : c'est le **hole punching**.
- Les adresses publiques sont découvertes par **STUN** et échangées via le serveur de coordination.
- Cela fonctionne dans la grande majorité des cas (box domestiques, 4G).

## Quand ça ne passe pas : les relais DERP

Certains réseaux rendent le hole punching impossible : NAT « symétrique », UDP bloqué (réseaux d'entreprise ou d'école).

Tailscale utilise alors un **relais DERP** :

- le trafic passe par un serveur relais en **HTTPS sur le port 443**, presque toujours autorisé ;
- les paquets restent **chiffrés de bout en bout** : le relais ne peut pas les lire ;
- une connexion commence souvent par DERP puis **bascule en direct** dès que possible.

**Conséquence** : ça marche toujours, mais un lien relayé est plus lent (latence plus élevée, débit limité).

## Les fonctions utiles au projet

| Fonction | Rôle |
|----------|------|
| **Auth keys** | Rejoindre le tailnet sans connexion interactive (réutilisables, éphémères, avec tags) |
| **Tags** | Identifier un groupe de machines (`tag:projet-k3s`) pour les ACL |
| **ACL** | Règles « qui peut joindre qui », appliquées **sur chaque machine** et non par un pare-feu central |
| **Routes de sous-réseau** | Une machine annonce un réseau situé derrière elle ; la route doit être **approuvée** |
| **MagicDNS** | Joindre une machine par son nom : `k3s-alice.<tailnet>.ts.net` |

## Dans notre cluster k3s

Avec l'option `--vpn-auth=name=tailscale,...`, k3s pilote Tailscale lui-même :

- il connecte le nœud au tailnet avec la clé fournie ;
- les nœuds communiquent avec leur **IP Tailscale** (d'où `node-external-ip` et `tls-san`) ;
- chaque nœud **annonce son sous-réseau de pods** (`10.42.x.0/24`) comme route Tailscale ;
- ces routes doivent être **approuvées** (`autoApprovers`), sinon le trafic entre pods de nœuds différents est perdu.

C'est exactement le symptôme rencontré lors de l'installation : `nslookup` en timeout tant que les routes n'étaient pas approuvées, car CoreDNS tournait sur un autre nœud.

## Pour observer soi-même

```bash
# Machines du tailnet et type de connexion (direct ou relay)
tailscale status

# IP Tailscale de la machine
tailscale ip -4

# Tester la connexion vers un autre nœud : direct ou via DERP ?
tailscale ping <IP_TAILSCALE>

# Diagnostic réseau : type de NAT, UDP disponible, relais DERP le plus proche
tailscale netcheck

# Routes installées par Tailscale (dont les sous-réseaux de pods des autres nœuds)
ip route show table 52

# Voir passer le trafic chiffré
sudo tcpdump -i tailscale0
```
